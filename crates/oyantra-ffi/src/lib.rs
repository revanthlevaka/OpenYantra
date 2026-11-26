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
}
