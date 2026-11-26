//! C/C++ ABI wrapper around `oyantra-core` for Unreal Engine, legacy C++, and Flutter FFI.

use std::ffi::{CStr, CString};
use std::os::raw::c_char;
use std::ptr;

use oyantra_core::OyantraDb;

/// Opaque handle to an open Oyantra database.
pub struct OyantraHandle {
    db: OyantraDb,
}

fn cstr_to_str<'a>(ptr: *const c_char) -> Option<&'a str> {
    if ptr.is_null() {
        return None;
    }
    unsafe { CStr::from_ptr(ptr) }.to_str().ok()
}

fn to_c_string(s: String) -> *mut c_char {
    CString::new(s)
        .unwrap_or_else(|_| CString::new(r#"{"error":"interior null byte"}"#).unwrap())
        .into_raw()
}

fn json_error(msg: &str) -> *mut c_char {
    let payload = serde_json::json!({ "error": msg }).to_string();
    to_c_string(payload)
}

/// Open (or create) an Oyantra SQLite WAL database at `db_path`. Returns NULL on error.
#[no_mangle]
pub extern "C" fn oyantra_open(db_path: *const c_char) -> *mut OyantraHandle {
    let Some(path) = cstr_to_str(db_path) else {
        return ptr::null_mut();
    };
    match OyantraDb::open(path) {
        Ok(db) => Box::into_raw(Box::new(OyantraHandle { db })),
        Err(_) => ptr::null_mut(),
    }
}

/// Close and free an `OyantraHandle`. Safe to pass NULL.
#[no_mangle]
pub extern "C" fn oyantra_close(handle: *mut OyantraHandle) {
    if !handle.is_null() {
        unsafe {
            drop(Box::from_raw(handle));
        }
    }
}

/// Write a memory record through Raksha + Mudra. Caller must free result via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_write_memory(
    handle: *mut OyantraHandle,
    sheet: *const c_char,
    topic: *const c_char,
    content: *const c_char,
    author: *const c_char,
    importance: u8,
) -> *mut c_char {
    if handle.is_null() {
        return json_error("null handle");
    }
    let db = unsafe { &(*handle).db };
    let (Some(sheet), Some(topic), Some(content)) =
        (cstr_to_str(sheet), cstr_to_str(topic), cstr_to_str(content))
    else {
        return json_error("invalid utf-8 or null argument");
    };
    let author = cstr_to_str(author).unwrap_or("cpp_client");

    match db.write_memory(sheet, topic, content, author, importance, true) {
        Ok(rec) => to_c_string(serde_json::to_string(&rec).unwrap_or_else(|e| e.to_string())),
        Err(e) => json_error(&e.to_string()),
    }
}

/// Search active memories and return JSON array. Caller must free via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_search(
    handle: *mut OyantraHandle,
    query: *const c_char,
    limit: usize,
) -> *mut c_char {
    if handle.is_null() {
        return json_error("null handle");
    }
    let db = unsafe { &(*handle).db };
    let Some(q) = cstr_to_str(query) else {
        return json_error("invalid query");
    };
    match db.search(q, limit.max(1)) {
        Ok(results) => to_c_string(serde_json::to_string(&results).unwrap_or_else(|e| e.to_string())),
        Err(e) => json_error(&e.to_string()),
    }
}

/// List active memories in a given sheet and return JSON array of `MemoryRecord`.
/// Caller must free via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_list_sheet(
    handle: *mut OyantraHandle,
    sheet: *const c_char,
    limit: usize,
) -> *mut c_char {
    if handle.is_null() {
        return json_error("null handle");
    }
    let db = unsafe { &(*handle).db };
    let Some(sheet) = cstr_to_str(sheet) else {
        return json_error("invalid sheet");
    };
    match db.list_sheet(sheet, limit.max(1)) {
        Ok(records) => to_c_string(serde_json::to_string(&records).unwrap_or_else(|e| e.to_string())),
        Err(e) => json_error(&e.to_string()),
    }
}

/// Topic-scoped soft-deletion (tombstone) returning JSON `{"tombstoned": count}`.
/// Caller must free via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_tombstone(
    handle: *mut OyantraHandle,
    sheet: *const c_char,
    topic: *const c_char,
    author: *const c_char,
) -> *mut c_char {
    if handle.is_null() {
        return json_error("null handle");
    }
    let db = unsafe { &(*handle).db };
    let (Some(sheet), Some(topic)) = (cstr_to_str(sheet), cstr_to_str(topic)) else {
        return json_error("invalid utf-8 or null argument");
    };
    let author = cstr_to_str(author).unwrap_or("cpp_client");
    match db.tombstone_topic(sheet, topic, author) {
        Ok(count) => to_c_string(serde_json::json!({ "tombstoned": count }).to_string()),
        Err(e) => json_error(&e.to_string()),
    }
}

/// Run Nidra dream consolidation and return JSON `DreamReport`.
/// Caller must free via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_dream(handle: *mut OyantraHandle) -> *mut c_char {
    if handle.is_null() {
        return json_error("null handle");
    }
    let db = unsafe { &(*handle).db };
    match oyantra_core::run_nidra_dream(db) {
        Ok(report) => to_c_string(serde_json::to_string(&report).unwrap_or_else(|e| e.to_string())),
        Err(e) => json_error(&e.to_string()),
    }
}

/// Detect the default on-device/local AI provider and return JSON `ProviderStatus`.
/// Caller must free via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_detect_ai() -> *mut c_char {
    let status = oyantra_core::detect_default_provider();
    to_c_string(serde_json::to_string(&status).unwrap_or_else(|e| e.to_string()))
}

/// Return database health summary as JSON. Caller must free via `oyantra_free_string`.
#[no_mangle]
pub extern "C" fn oyantra_health(handle: *mut OyantraHandle) -> *mut c_char {
    if handle.is_null() {
        return json_error("null handle");
    }
    let db = unsafe { &(*handle).db };
    match db.health_summary() {
        Ok(summary) => {
            to_c_string(serde_json::to_string(&summary).unwrap_or_else(|e| e.to_string()))
        }
        Err(e) => json_error(&e.to_string()),
    }
}

/// Free any string returned by `oyantra_*` functions. Safe to pass NULL.
#[no_mangle]
pub extern "C" fn oyantra_free_string(ptr: *mut c_char) {
    if !ptr.is_null() {
        unsafe {
            drop(CString::from_raw(ptr));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ffi_roundtrip_open_write_search_health_close() {
        let dir = std::env::temp_dir().join("oyantra_ffi_test.sqlite");
        let _ = std::fs::remove_file(&dir);
        let c_path = CString::new(dir.to_str().unwrap()).unwrap();

        let h = oyantra_open(c_path.as_ptr());
        assert!(!h.is_null());

        let sheet = CString::new("Beliefs & Principles").unwrap();
        let topic = CString::new("Unreal C++").unwrap();
        let content = CString::new("Use oyantra.h C ABI inside Unreal ThirdParty module").unwrap();
        let author = CString::new("unreal_editor").unwrap();

        let write_res = oyantra_write_memory(
            h,
            sheet.as_ptr(),
            topic.as_ptr(),
            content.as_ptr(),
            author.as_ptr(),
            9,
        );
        let write_str = unsafe { CStr::from_ptr(write_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(write_res);
        assert!(write_str.contains("Unreal C++"));

        let q = CString::new("Unreal").unwrap();
        let search_res = oyantra_search(h, q.as_ptr(), 5);
        let search_str = unsafe { CStr::from_ptr(search_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(search_res);
        assert!(search_str.contains("oyantra.h"));

        let health_res = oyantra_health(h);
        let health_str = unsafe { CStr::from_ptr(health_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(health_res);
        assert!(health_str.contains("active_memories"));

        oyantra_close(h);
        let _ = std::fs::remove_file(&dir);
    }

    #[test]
    fn ffi_list_sheet_tombstone_dream_and_detect_ai() {
        let dir = std::env::temp_dir().join("oyantra_ffi_phase2_test.sqlite");
        let _ = std::fs::remove_file(&dir);
        let c_path = CString::new(dir.to_str().unwrap()).unwrap();

        let h = oyantra_open(c_path.as_ptr());
        assert!(!h.is_null());

        let sheet = CString::new("Projects & Work").unwrap();
        let topic = CString::new("Flutter FFI").unwrap();
        let content = CString::new("Bind liboyantra_ffi directly via dart:ffi").unwrap();
        let author = CString::new("flutter_test").unwrap();

        let write_res = oyantra_write_memory(
            h,
            sheet.as_ptr(),
            topic.as_ptr(),
            content.as_ptr(),
            author.as_ptr(),
            8,
        );
        oyantra_free_string(write_res);

        // 1. list_sheet
        let list_res = oyantra_list_sheet(h, sheet.as_ptr(), 10);
        let list_str = unsafe { CStr::from_ptr(list_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(list_res);
        let listed: serde_json::Value = serde_json::from_str(&list_str).unwrap();
        let arr = listed.as_array().expect("list_sheet should return JSON array");
        assert_eq!(arr.len(), 1);
        assert_eq!(arr[0]["topic"], "Flutter FFI");

        // 2. dream
        let dream_res = oyantra_dream(h);
        let dream_str = unsafe { CStr::from_ptr(dream_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(dream_res);
        let dream_val: serde_json::Value = serde_json::from_str(&dream_str).unwrap();
        assert!(dream_val.get("open_loops_reviewed").is_some());
        assert!(dream_val.get("summary").is_some());
        assert!(dream_val.get("provider").is_some());

        // 3. detect_ai
        let ai_res = oyantra_detect_ai();
        let ai_str = unsafe { CStr::from_ptr(ai_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(ai_res);
        let ai_val: serde_json::Value = serde_json::from_str(&ai_str).unwrap();
        assert!(ai_val.get("provider").is_some());
        assert!(ai_val.get("available").is_some());

        // 4. tombstone
        let tomb_res = oyantra_tombstone(h, sheet.as_ptr(), topic.as_ptr(), author.as_ptr());
        let tomb_str = unsafe { CStr::from_ptr(tomb_res) }.to_str().unwrap().to_owned();
        oyantra_free_string(tomb_res);
        let tomb_val: serde_json::Value = serde_json::from_str(&tomb_str).unwrap();
        assert_eq!(tomb_val["tombstoned"], 1);

        // Verify list_sheet is now empty after tombstone
        let list_after_res = oyantra_list_sheet(h, sheet.as_ptr(), 10);
        let list_after_str = unsafe { CStr::from_ptr(list_after_res) }
            .to_str()
            .unwrap()
            .to_owned();
        oyantra_free_string(list_after_res);
        let listed_after: serde_json::Value = serde_json::from_str(&list_after_str).unwrap();
        assert_eq!(listed_after.as_array().unwrap().len(), 0);

        oyantra_close(h);
        let _ = std::fs::remove_file(&dir);
    }

    #[test]
    fn ffi_null_handle_returns_json_error() {
        let sheet = CString::new("Projects & Work").unwrap();
        let topic = CString::new("Test").unwrap();
        let author = CString::new("tester").unwrap();

        for ptr in [
            oyantra_list_sheet(ptr::null_mut(), sheet.as_ptr(), 5),
            oyantra_tombstone(ptr::null_mut(), sheet.as_ptr(), topic.as_ptr(), author.as_ptr()),
            oyantra_dream(ptr::null_mut()),
        ] {
            let s = unsafe { CStr::from_ptr(ptr) }.to_str().unwrap().to_owned();
            oyantra_free_string(ptr);
            assert!(s.contains("null handle"), "unexpected error payload: {s}");
        }
    }
}
