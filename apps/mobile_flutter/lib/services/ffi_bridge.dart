import 'dart:convert';
import 'dart:ffi';
import 'dart:io' show Platform;

/// Opaque handle to an open Oyantra SQLite WAL database (`OyantraHandle*`).
final class OyantraHandle extends Opaque {}

// ---------------------------------------------------------------------------
// C ABI typedefs
// ---------------------------------------------------------------------------

typedef _OyantraOpenC = Pointer<OyantraHandle> Function(Pointer<Uint8> dbPath);
typedef _OyantraOpenDart = Pointer<OyantraHandle> Function(
  Pointer<Uint8> dbPath,
);

typedef _OyantraCloseC = Void Function(Pointer<OyantraHandle> handle);
typedef _OyantraCloseDart = void Function(Pointer<OyantraHandle> handle);

typedef _OyantraWriteMemoryC = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> sheet,
  Pointer<Uint8> topic,
  Pointer<Uint8> content,
  Pointer<Uint8> author,
  Uint8 importance,
);
typedef _OyantraWriteMemoryDart = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> sheet,
  Pointer<Uint8> topic,
  Pointer<Uint8> content,
  Pointer<Uint8> author,
  int importance,
);

typedef _OyantraSearchC = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> query,
  Size limit,
);
typedef _OyantraSearchDart = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> query,
  int limit,
);

typedef _OyantraListSheetC = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> sheet,
  Size limit,
);
typedef _OyantraListSheetDart = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> sheet,
  int limit,
);

typedef _OyantraTombstoneC = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> sheet,
  Pointer<Uint8> topic,
  Pointer<Uint8> author,
);
typedef _OyantraTombstoneDart = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
  Pointer<Uint8> sheet,
  Pointer<Uint8> topic,
  Pointer<Uint8> author,
);

typedef _OyantraDreamC = Pointer<Uint8> Function(Pointer<OyantraHandle> handle);
typedef _OyantraDreamDart = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
);

typedef _OyantraDetectAiC = Pointer<Uint8> Function();
typedef _OyantraDetectAiDart = Pointer<Uint8> Function();

typedef _OyantraHealthC = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
);
typedef _OyantraHealthDart = Pointer<Uint8> Function(
  Pointer<OyantraHandle> handle,
);

typedef _OyantraFreeStringC = Void Function(Pointer<Uint8> ptr);
typedef _OyantraFreeStringDart = void Function(Pointer<Uint8> ptr);

typedef _CMallocC = Pointer<Uint8> Function(Size size);
typedef _CMallocDart = Pointer<Uint8> Function(int size);

typedef _CFreeC = Void Function(Pointer<Uint8> ptr);
typedef _CFreeDart = void Function(Pointer<Uint8> ptr);

/// Exception thrown when an `oyantra-ffi` call returns an `{"error": ...}`
/// payload or fails to open a database handle.
class OyantraFfiException implements Exception {
  final String message;
  const OyantraFfiException(this.message);

  @override
  String toString() => 'OyantraFfiException: $message';
}

/// Pure `dart:ffi` bridge to `liboyantra_ffi` (`oyantra-ffi` C ABI).
///
/// Loads the platform-appropriate shared library (or `DynamicLibrary.process()`
/// on iOS/macOS when statically linked) and exposes typed Dart methods over
/// the underlying SQLite WAL + Raksha + Mudra + Nidra core.
class OyantraFfiBridge {
  final DynamicLibrary _lib;

  late final _OyantraOpenDart _open;
  late final _OyantraCloseDart _close;
  late final _OyantraWriteMemoryDart _writeMemory;
  late final _OyantraSearchDart _search;
  late final _OyantraListSheetDart _listSheet;
  late final _OyantraTombstoneDart _tombstone;
  late final _OyantraDreamDart _dream;
  late final _OyantraDetectAiDart _detectAi;
  late final _OyantraHealthDart _health;
  late final _OyantraFreeStringDart _freeString;

  late final _CMallocDart _cMalloc;
  late final _CFreeDart _cFree;

  Pointer<OyantraHandle> _handle = nullptr;

  OyantraFfiBridge._(this._lib) {
    _open = _lib.lookupFunction<_OyantraOpenC, _OyantraOpenDart>(
      'oyantra_open',
    );
    _close = _lib.lookupFunction<_OyantraCloseC, _OyantraCloseDart>(
      'oyantra_close',
    );
    _writeMemory =
        _lib.lookupFunction<_OyantraWriteMemoryC, _OyantraWriteMemoryDart>(
      'oyantra_write_memory',
    );
    _search = _lib.lookupFunction<_OyantraSearchC, _OyantraSearchDart>(
      'oyantra_search',
    );
    _listSheet = _lib.lookupFunction<_OyantraListSheetC, _OyantraListSheetDart>(
      'oyantra_list_sheet',
    );
    _tombstone = _lib.lookupFunction<_OyantraTombstoneC, _OyantraTombstoneDart>(
      'oyantra_tombstone',
    );
    _dream = _lib.lookupFunction<_OyantraDreamC, _OyantraDreamDart>(
      'oyantra_dream',
    );
    _detectAi = _lib.lookupFunction<_OyantraDetectAiC, _OyantraDetectAiDart>(
      'oyantra_detect_ai',
    );
    _health = _lib.lookupFunction<_OyantraHealthC, _OyantraHealthDart>(
      'oyantra_health',
    );
    _freeString =
        _lib.lookupFunction<_OyantraFreeStringC, _OyantraFreeStringDart>(
      'oyantra_free_string',
    );

    final libc = _openLibc();
    _cMalloc = libc.lookupFunction<_CMallocC, _CMallocDart>('malloc');
    _cFree = libc.lookupFunction<_CFreeC, _CFreeDart>('free');
  }

  /// Creates an [OyantraFfiBridge] using the default platform library loader.
  ///
  /// - iOS / macOS: tries `DynamicLibrary.process()` first, falling back to
  ///   `DynamicLibrary.open('liboyantra_ffi.dylib')` on macOS.
  /// - Android / Linux: `DynamicLibrary.open('liboyantra_ffi.so')`.
  /// - Windows: `DynamicLibrary.open('oyantra_ffi.dll')`.
  factory OyantraFfiBridge({DynamicLibrary? library}) {
    return OyantraFfiBridge._(library ?? _loadDefaultLibrary());
  }

  static DynamicLibrary _loadDefaultLibrary() {
    if (Platform.isIOS) {
      return DynamicLibrary.process();
    }
    if (Platform.isMacOS) {
      try {
        final proc = DynamicLibrary.process();
        if (proc.providesSymbol('oyantra_open')) {
          return proc;
        }
      } catch (_) {
        // Fall through to dylib load.
      }
      return DynamicLibrary.open('liboyantra_ffi.dylib');
    }
    if (Platform.isAndroid || Platform.isLinux) {
      return DynamicLibrary.open('liboyantra_ffi.so');
    }
    if (Platform.isWindows) {
      return DynamicLibrary.open('oyantra_ffi.dll');
    }
    throw UnsupportedError(
      'Unsupported platform for oyantra-ffi: ${Platform.operatingSystem}',
    );
  }

  static DynamicLibrary _openLibc() {
    if (Platform.isWindows) {
      return DynamicLibrary.open('msvcrt.dll');
    }
    return DynamicLibrary.process();
  }

  bool get isOpen => _handle != nullptr;

  /// Opens (or creates) an Oyantra SQLite WAL database at [dbPath].
  void open(String dbPath) {
    close();
    final cPath = _toCString(dbPath);
    try {
      final h = _open(cPath);
      if (h == nullptr) {
        throw OyantraFfiException('Failed to open Oyantra database at $dbPath');
      }
      _handle = h;
    } finally {
      _cFree(cPath);
    }
  }

  /// Closes the open database handle. Safe to call multiple times.
  void close() {
    if (_handle != nullptr) {
      _close(_handle);
      _handle = nullptr;
    }
  }

  /// Writes a memory record through Raksha + Mudra and returns the created
  /// `MemoryRecord` JSON map.
  Map<String, dynamic> writeMemory({
    required String sheet,
    required String topic,
    required String content,
    String author = 'flutter_client',
    int importance = 5,
  }) {
    final h = _requireHandle();
    final cSheet = _toCString(sheet);
    final cTopic = _toCString(topic);
    final cContent = _toCString(content);
    final cAuthor = _toCString(author);
    try {
      final resPtr = _writeMemory(
        h,
        cSheet,
        cTopic,
        cContent,
        cAuthor,
        importance.clamp(1, 10),
      );
      return _decodeJsonMap(_readAndFreeCString(resPtr));
    } finally {
      _cFree(cSheet);
      _cFree(cTopic);
      _cFree(cContent);
      _cFree(cAuthor);
    }
  }

  /// Hybrid search across active memories; returns a list of `SearchResult` maps.
  List<Map<String, dynamic>> search(String query, {int limit = 10}) {
    final h = _requireHandle();
    final cQuery = _toCString(query);
    try {
      final resPtr = _search(h, cQuery, limit < 1 ? 1 : limit);
      return _decodeJsonList(_readAndFreeCString(resPtr));
    } finally {
      _cFree(cQuery);
    }
  }

  /// Lists active `MemoryRecord` entries in [sheet].
  List<Map<String, dynamic>> listSheet(String sheet, {int limit = 50}) {
    final h = _requireHandle();
    final cSheet = _toCString(sheet);
    try {
      final resPtr = _listSheet(h, cSheet, limit < 1 ? 1 : limit);
      return _decodeJsonList(_readAndFreeCString(resPtr));
    } finally {
      _cFree(cSheet);
    }
  }

  /// Soft-deletes (tombstones) [topic] in [sheet] and returns the count of
  /// tombstoned records.
  int tombstone({
    required String sheet,
    required String topic,
    String author = 'flutter_client',
  }) {
    final h = _requireHandle();
    final cSheet = _toCString(sheet);
    final cTopic = _toCString(topic);
    final cAuthor = _toCString(author);
    try {
      final resPtr = _tombstone(h, cSheet, cTopic, cAuthor);
      final map = _decodeJsonMap(_readAndFreeCString(resPtr));
      return (map['tombstoned'] as num?)?.toInt() ?? 0;
    } finally {
      _cFree(cSheet);
      _cFree(cTopic);
      _cFree(cAuthor);
    }
  }

  /// Runs Nidra dream consolidation and returns the `DreamReport` JSON map.
  Map<String, dynamic> dream() {
    final h = _requireHandle();
    final resPtr = _dream(h);
    return _decodeJsonMap(_readAndFreeCString(resPtr));
  }

  /// Detects the default on-device/local AI provider (`ProviderStatus` JSON map).
  Map<String, dynamic> detectAi() {
    final resPtr = _detectAi();
    return _decodeJsonMap(_readAndFreeCString(resPtr));
  }

  /// Returns the database `HealthSummary` JSON map.
  Map<String, dynamic> health() {
    final h = _requireHandle();
    final resPtr = _health(h);
    return _decodeJsonMap(_readAndFreeCString(resPtr));
  }

  // ---------------------------------------------------------------------------
  // Internal helpers
  // ---------------------------------------------------------------------------

  Pointer<OyantraHandle> _requireHandle() {
    if (_handle == nullptr) {
      throw const OyantraFfiException(
        'Database handle is not open. Call open(dbPath) first.',
      );
    }
    return _handle;
  }

  Pointer<Uint8> _toCString(String value) {
    final units = utf8.encode(value);
    final ptr = _cMalloc(units.length + 1);
    if (ptr == nullptr) {
      throw const OyantraFfiException(
        'Failed to allocate native memory for UTF-8 string.',
      );
    }
    ptr.asTypedList(units.length).setAll(0, units);
    ptr[units.length] = 0;
    return ptr;
  }

  String _readAndFreeCString(Pointer<Uint8> ptr) {
    if (ptr == nullptr) {
      throw const OyantraFfiException(
        'Oyantra FFI returned a null string pointer.',
      );
    }
    try {
      var length = 0;
      while (ptr[length] != 0) {
        length++;
      }
      return utf8.decode(ptr.asTypedList(length));
    } finally {
      _freeString(ptr);
    }
  }

  Map<String, dynamic> _decodeJsonMap(String raw) {
    final decoded = jsonDecode(raw);
    if (decoded is Map<String, dynamic>) {
      if (decoded.containsKey('error')) {
        throw OyantraFfiException(decoded['error'].toString());
      }
      return decoded;
    }
    throw OyantraFfiException('Expected JSON object, got: $raw');
  }

  List<Map<String, dynamic>> _decodeJsonList(String raw) {
    final decoded = jsonDecode(raw);
    if (decoded is Map<String, dynamic> && decoded.containsKey('error')) {
      throw OyantraFfiException(decoded['error'].toString());
    }
    if (decoded is List) {
      return decoded.cast<Map<String, dynamic>>();
    }
    throw OyantraFfiException('Expected JSON array, got: $raw');
  }
}
