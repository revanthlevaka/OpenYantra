#ifndef OYANTRA_FFI_H
#define OYANTRA_FFI_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Opaque handle to an open Oyantra SQLite WAL database. */
typedef struct OyantraHandle OyantraHandle;

/** Open (or create) an Oyantra database at `db_path`. Returns NULL on error. */
OyantraHandle *oyantra_open(const char *db_path);

/** Close and free an OyantraHandle. Safe to pass NULL. */
void oyantra_close(OyantraHandle *handle);

/** Write a memory record through Raksha + Mudra. Caller must free with `oyantra_free_string`. */
char *oyantra_write_memory(
    OyantraHandle *handle,
    const char *sheet,
    const char *topic,
    const char *content,
    const char *author,
    uint8_t importance
);

/** Hybrid search across active memories; returns JSON string. Free with `oyantra_free_string`. */
char *oyantra_search(OyantraHandle *handle, const char *query, size_t limit);

/** Return database health summary as JSON string. Free with `oyantra_free_string`. */
char *oyantra_health(OyantraHandle *handle);

/** Free any string returned by `oyantra_*` functions. Safe to pass NULL. */
void oyantra_free_string(char *ptr);

#ifdef __cplusplus
}
#endif

#endif /* OYANTRA_FFI_H */
