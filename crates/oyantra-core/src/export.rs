use crate::db::{MemoryRecord, OyantraDb};
use crate::Result;
use std::collections::BTreeMap;
use std::fs::File;
use std::io::Write;
use std::path::Path;
use zip::write::SimpleFileOptions;
use zip::{CompressionMethod, ZipWriter};

const MIMETYPE: &str = "application/vnd.oasis.opendocument.spreadsheet";

const MANIFEST_XML: &str = r#"<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
  <manifest:file-entry manifest:full-path="/" manifest:version="1.2" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>
  <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>"#;

fn xml_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&apos;"),
            _ => out.push(ch),
        }
    }
    out
}

fn append_cell(xml: &mut String, val: &str) {
    let esc = xml_escape(val);
    xml.push_str("<table:table-cell office:value-type=\"string\"><text:p>");
    xml.push_str(&esc);
    xml.push_str("</text:p></table:table-cell>");
}

/// Export all active memories in `OyantraDb` to an ISO/IEC 26300 `.ods` spreadsheet.
pub fn export_to_ods(db: &OyantraDb, out_path: impl AsRef<Path>) -> Result<usize> {
    let records = db.list_all_active()?;
    let mut by_sheet: BTreeMap<String, Vec<MemoryRecord>> = BTreeMap::new();
    for r in &records {
        by_sheet.entry(r.sheet.clone()).or_default().push(r.clone());
    }
    if by_sheet.is_empty() {
        by_sheet.insert("Inbox".to_string(), Vec::new());
    }

    let mut content = String::from(
        r#"<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2">
<office:body><office:spreadsheet>"#,
    );

    for (sheet, rows) in &by_sheet {
        content.push_str(&format!(
            "<table:table table:name=\"{}\">",
            xml_escape(sheet)
        ));
        content.push_str("<table:table-row>");
        for h in ["Topic", "Content", "Author", "Importance", "Confidence", "Status", "Mudra", "Updated"] {
            append_cell(&mut content, h);
        }
        content.push_str("</table:table-row>");

        for r in rows {
            content.push_str("<table:table-row>");
            append_cell(&mut content, &r.topic);
            append_cell(&mut content, &r.content);
            append_cell(&mut content, &r.author);
            append_cell(&mut content, &r.importance.to_string());
            append_cell(&mut content, &format!("{:.2}", r.confidence));
            append_cell(&mut content, &r.lifecycle);
            append_cell(&mut content, &r.mudra);
            append_cell(&mut content, &r.updated_at);
            content.push_str("</table:table-row>");
        }
        content.push_str("</table:table>");
    }
    content.push_str("</office:spreadsheet></office:body></office:document-content>");

    let file = File::create(out_path)?;
    let mut zip = ZipWriter::new(file);

    // ODF requires mimetype to be the first entry and stored uncompressed
    let stored = SimpleFileOptions::default().compression_method(CompressionMethod::Stored);
    zip.start_file("mimetype", stored)
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
    zip.write_all(MIMETYPE.as_bytes())?;

    let deflated = SimpleFileOptions::default().compression_method(CompressionMethod::Deflated);
    zip.start_file("META-INF/manifest.xml", deflated)
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
    zip.write_all(MANIFEST_XML.as_bytes())?;

    zip.start_file("content.xml", deflated)
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
    zip.write_all(content.as_bytes())?;

    zip.finish()
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;

    Ok(records.len())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Read;

    #[test]
    fn exports_valid_ods_archive() {
        let dir = std::env::temp_dir().join(format!("oyantra_ods_test_{}", uuid::Uuid::new_v4()));
        std::fs::create_dir_all(&dir).unwrap();
        let db = OyantraDb::open(dir.join("oyantra.db")).unwrap();
        db.write_memory("Beliefs", "Storage", "Markdown & SQLite WAL", "Architect", 9, true)
            .unwrap();

        let ods_path = dir.join("chitrapat.ods");
        let count = export_to_ods(&db, &ods_path).unwrap();
        assert_eq!(count, 1);

        let f = File::open(&ods_path).unwrap();
        let mut archive = zip::ZipArchive::new(f).unwrap();
        let mut mime = String::new();
        archive.by_name("mimetype").unwrap().read_to_string(&mut mime).unwrap();
        assert_eq!(mime, MIMETYPE);

        let mut xml = String::new();
        archive.by_name("content.xml").unwrap().read_to_string(&mut xml).unwrap();
        assert!(xml.contains("Markdown &amp; SQLite WAL"));

        let _ = std::fs::remove_dir_all(&dir);
    }
}
