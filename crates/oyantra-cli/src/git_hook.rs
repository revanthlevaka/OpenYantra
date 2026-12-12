use oyantra_core::OyantraDb;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

/// Install `.git/hooks/post-commit` in `repo_path` to invoke `<binary_path> hook-ingest`.
/// Sets executable permissions (`0o755`) on Unix.
pub fn install_git_hook(
    repo_path: &Path,
    binary_path: &Path,
) -> Result<PathBuf, Box<dyn std::error::Error>> {
    let git_dir = repo_path.join(".git");
    if !git_dir.exists() {
        return Err(format!("Not a git repository (missing {})", git_dir.display()).into());
    }

    let hooks_dir = git_dir.join("hooks");
    fs::create_dir_all(&hooks_dir)?;

    let hook_path = hooks_dir.join("post-commit");
    let escaped_bin = binary_path.to_string_lossy().replace('"', "\\\"");
    let script =
        format!("#!/usr/bin/env sh\n\"{escaped_bin}\" hook-ingest >/dev/null 2>&1 || true\n");
    fs::write(&hook_path, script)?;

    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mut perms = fs::metadata(&hook_path)?.permissions();
        perms.set_mode(0o755);
        fs::set_permissions(&hook_path, perms)?;
    }

    Ok(hook_path)
}

/// Run `git log -1 --pretty=format:%H|%s` in `repo_path` and record the commit to `"Session Log"`.
/// Tags the entry with `[REVERTED / SUPERSEDED]` if the commit subject starts with `Revert`.
pub fn ingest_latest_commit(
    db: &OyantraDb,
    repo_path: &Path,
) -> Result<String, Box<dyn std::error::Error>> {
    let output = Command::new("git")
        .arg("-C")
        .arg(repo_path)
        .args(["log", "-1", "--pretty=format:%H|%s"])
        .output()?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("git log failed: {}", stderr.trim()).into());
    }

    let raw = String::from_utf8_lossy(&output.stdout).trim().to_string();
    let (hash, subject) = raw
        .split_once('|')
        .ok_or_else(|| format!("Unexpected git log output: {raw}"))?;

    let short_hash = &hash[..hash.len().min(8)];
    let topic = format!("commit:{short_hash}");
    let content = if subject.starts_with("Revert") {
        format!("[REVERTED / SUPERSEDED] {hash} {subject}")
    } else {
        format!("{hash} {subject}")
    };

    db.write_memory("Session Log", &topic, &content, "git-hook", 5, true)?;
    Ok(content)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn temp_dir(name: &str) -> PathBuf {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let dir = std::env::temp_dir().join(format!("oyantra_hook_{name}_{nanos}"));
        fs::create_dir_all(&dir).expect("create temp dir");
        dir
    }

    #[test]
    fn install_git_hook_creates_executable_post_commit() {
        let repo = temp_dir("install");
        fs::create_dir_all(repo.join(".git")).expect("create .git");
        let bin = PathBuf::from("/usr/local/bin/yantra");

        let hook_path = install_git_hook(&repo, &bin).expect("install hook");
        assert_eq!(hook_path, repo.join(".git/hooks/post-commit"));
        assert!(hook_path.exists());

        let contents = fs::read_to_string(&hook_path).expect("read hook");
        assert!(contents.contains("/usr/local/bin/yantra"));
        assert!(contents.contains("hook-ingest"));

        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = fs::metadata(&hook_path).unwrap().permissions().mode();
            assert_ne!(mode & 0o111, 0, "hook must be executable");
        }

        let _ = fs::remove_dir_all(repo);
    }

    #[test]
    fn ingest_latest_commit_records_normal_and_revert_commits() {
        let repo = temp_dir("ingest");
        let db_path = repo.join("oyantra.db");
        let db = OyantraDb::open(&db_path).expect("open db");

        let run_git = |args: &[&str]| {
            let out = Command::new("git")
                .arg("-C")
                .arg(&repo)
                .args(args)
                .output()
                .expect("run git");
            assert!(
                out.status.success(),
                "git {:?} failed: {}",
                args,
                String::from_utf8_lossy(&out.stderr)
            );
        };

        run_git(&["init"]);
        run_git(&["config", "user.name", "Oyantra Test"]);
        run_git(&["config", "user.email", "test@oyantra.local"]);

        fs::write(repo.join("README.md"), "hello\n").expect("write file");
        run_git(&["add", "README.md"]);
        run_git(&["commit", "-m", "feat: add readme"]);

        let normal = ingest_latest_commit(&db, &repo).expect("ingest normal commit");
        assert!(normal.contains("feat: add readme"));
        assert!(!normal.contains("[REVERTED / SUPERSEDED]"));

        fs::write(repo.join("README.md"), "reverted\n").expect("update file");
        run_git(&["add", "README.md"]);
        run_git(&["commit", "-m", "Revert \"feat: add readme\""]);

        let reverted = ingest_latest_commit(&db, &repo).expect("ingest revert commit");
        assert!(reverted.starts_with("[REVERTED / SUPERSEDED]"));
        assert!(reverted.contains("Revert \"feat: add readme\""));

        let logs = db.list_sheet("Session Log", 10).expect("list session log");
        assert_eq!(logs.len(), 2);

        let _ = fs::remove_dir_all(repo);
    }
}
