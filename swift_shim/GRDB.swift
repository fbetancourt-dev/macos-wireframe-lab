import Foundation
import Glibc

public enum DatabaseError: Error, LocalizedError {
    case libraryUnavailable(String)
    case sqliteError(code: Int32, message: String)

    public var errorDescription: String? {
        switch self {
        case .libraryUnavailable(let msg): return "SQLite library error: \(msg)"
        case .sqliteError(let code, let msg): return "SQLite error \(code): \(msg)"
        }
    }
}

public protocol DatabaseValueConvertible {}
extension Int: DatabaseValueConvertible {}
extension Int64: DatabaseValueConvertible {}
extension Double: DatabaseValueConvertible {}
extension String: DatabaseValueConvertible {}
extension Bool: DatabaseValueConvertible {}
extension Data: DatabaseValueConvertible {}

public struct StatementArguments: ExpressibleByArrayLiteral {
    let values: [Any?]
    public init(_ values: [Any?] = []) { self.values = values }
    public init(arrayLiteral elements: (any DatabaseValueConvertible)?...) {
        self.values = elements
    }
}

private final class SQLite3Loader {
    static let shared = SQLite3Loader()

    typealias OpenV2Fn = @convention(c) (UnsafePointer<CChar>?, UnsafeMutablePointer<OpaquePointer?>?, Int32, UnsafePointer<CChar>?) -> Int32
    typealias CloseV2Fn = @convention(c) (OpaquePointer?) -> Int32
    typealias ErrmsgFn = @convention(c) (OpaquePointer?) -> UnsafePointer<CChar>?
    typealias PrepareV2Fn = @convention(c) (OpaquePointer?, UnsafePointer<CChar>?, Int32, UnsafeMutablePointer<OpaquePointer?>?, UnsafeMutablePointer<UnsafePointer<CChar>?>?) -> Int32
    typealias StepFn = @convention(c) (OpaquePointer?) -> Int32
    typealias FinalizeFn = @convention(c) (OpaquePointer?) -> Int32
    typealias BindNullFn = @convention(c) (OpaquePointer?, Int32) -> Int32
    typealias BindInt64Fn = @convention(c) (OpaquePointer?, Int32, Int64) -> Int32
    typealias BindDoubleFn = @convention(c) (OpaquePointer?, Int32, Double) -> Int32
    typealias BindTextFn = @convention(c) (OpaquePointer?, Int32, UnsafePointer<CChar>?, Int32, UnsafeMutableRawPointer?) -> Int32
    typealias BindBlobFn = @convention(c) (OpaquePointer?, Int32, UnsafeRawPointer?, Int32, UnsafeMutableRawPointer?) -> Int32
    typealias ColCountFn = @convention(c) (OpaquePointer?) -> Int32
    typealias ColNameFn = @convention(c) (OpaquePointer?, Int32) -> UnsafePointer<CChar>?
    typealias ColTypeFn = @convention(c) (OpaquePointer?, Int32) -> Int32
    typealias ColInt64Fn = @convention(c) (OpaquePointer?, Int32) -> Int64
    typealias ColDoubleFn = @convention(c) (OpaquePointer?, Int32) -> Double
    typealias ColTextFn = @convention(c) (OpaquePointer?, Int32) -> UnsafePointer<UInt8>?
    typealias ColBytesFn = @convention(c) (OpaquePointer?, Int32) -> Int32
    typealias ColBlobFn = @convention(c) (OpaquePointer?, Int32) -> UnsafeRawPointer?

    let handle: UnsafeMutableRawPointer?
    let openV2: OpenV2Fn?
    let closeV2: CloseV2Fn?
    let errmsg: ErrmsgFn?
    let prepareV2: PrepareV2Fn?
    let step: StepFn?
    let finalize: FinalizeFn?
    let bindNull: BindNullFn?
    let bindInt64: BindInt64Fn?
    let bindDouble: BindDoubleFn?
    let bindText: BindTextFn?
    let bindBlob: BindBlobFn?
    let columnCount: ColCountFn?
    let columnName: ColNameFn?
    let columnType: ColTypeFn?
    let columnInt64: ColInt64Fn?
    let columnDouble: ColDoubleFn?
    let columnText: ColTextFn?
    let columnBytes: ColBytesFn?
    let columnBlob: ColBlobFn?

    private init() {
        let h = dlopen("libsqlite3.so.0", RTLD_LAZY) ?? dlopen("libsqlite3.so", RTLD_LAZY)
        self.handle = h
        func sym<T>(_ name: String) -> T? {
            guard let h = h, let p = dlsym(h, name) else { return nil }
            return unsafeBitCast(p, to: T.self)
        }
        self.openV2 = sym("sqlite3_open_v2")
        self.closeV2 = sym("sqlite3_close_v2")
        self.errmsg = sym("sqlite3_errmsg")
        self.prepareV2 = sym("sqlite3_prepare_v2")
        self.step = sym("sqlite3_step")
        self.finalize = sym("sqlite3_finalize")
        self.bindNull = sym("sqlite3_bind_null")
        self.bindInt64 = sym("sqlite3_bind_int64")
        self.bindDouble = sym("sqlite3_bind_double")
        self.bindText = sym("sqlite3_bind_text")
        self.bindBlob = sym("sqlite3_bind_blob")
        self.columnCount = sym("sqlite3_column_count")
        self.columnName = sym("sqlite3_column_name")
        self.columnType = sym("sqlite3_column_type")
        self.columnInt64 = sym("sqlite3_column_int64")
        self.columnDouble = sym("sqlite3_column_double")
        self.columnText = sym("sqlite3_column_text")
        self.columnBytes = sym("sqlite3_column_bytes")
        self.columnBlob = sym("sqlite3_column_blob")
    }
}

private let SQLITE_OK: Int32 = 0
private let SQLITE_ROW: Int32 = 100
private let SQLITE_DONE: Int32 = 101
private let SQLITE_TRANSIENT = UnsafeMutableRawPointer(bitPattern: -1)
private let SQLITE_OPEN_READWRITE: Int32 = 0x00000002
private let SQLITE_OPEN_CREATE: Int32 = 0x00000004
private let SQLITE_INTEGER: Int32 = 1
private let SQLITE_FLOAT: Int32 = 2
private let SQLITE_TEXT: Int32 = 3
private let SQLITE_BLOB: Int32 = 4
private let SQLITE_NULL: Int32 = 5

public final class Row {
    private let columns: [String: Any?]
    public let columnNames: [String]

    init(columns: [String: Any?], columnNames: [String]) {
        self.columns = columns
        self.columnNames = columnNames
    }

    public subscript(columnName: String) -> Any? {
        return columns[columnName] ?? nil
    }

    public func string(forColumn name: String) -> String? {
        return columns[name] as? String
    }

    public func int64(forColumn name: String) -> Int64? {
        if let v = columns[name] as? Int64 { return v }
        if let v = columns[name] as? Int { return Int64(v) }
        return nil
    }

    public func int(forColumn name: String) -> Int? {
        if let v = columns[name] as? Int64 { return Int(v) }
        return columns[name] as? Int
    }

    public func double(forColumn name: String) -> Double? {
        if let v = columns[name] as? Double { return v }
        if let v = columns[name] as? Int64 { return Double(v) }
        return nil
    }

    public static func fetchAll(_ db: Database, sql: String, arguments: StatementArguments = StatementArguments()) throws -> [Row] {
        return try db.query(sql: sql, arguments: arguments)
    }

    public static func fetchOne(_ db: Database, sql: String, arguments: StatementArguments = StatementArguments()) throws -> Row? {
        return try db.query(sql: sql, arguments: arguments).first
    }
}

public final class Database {
    fileprivate let dbPtr: OpaquePointer
    private var isValid: Bool = true

    init(dbPtr: OpaquePointer) {
        self.dbPtr = dbPtr
    }

    fileprivate func invalidate() {
        isValid = false
    }

    private func currentError(_ code: Int32) -> DatabaseError {
        let s = SQLite3Loader.shared
        let msg = s.errmsg?(dbPtr).map { String(cString: $0) } ?? "SQLite error"
        return .sqliteError(code: code, message: msg)
    }

    private func bind(_ stmt: OpaquePointer, arguments: StatementArguments) throws {
        let s = SQLite3Loader.shared
        for (idx0, val) in arguments.values.enumerated() {
            let idx = Int32(idx0 + 1)
            let rc: Int32
            if val == nil {
                rc = s.bindNull?(stmt, idx) ?? -1
            } else if let v = val as? Int64 {
                rc = s.bindInt64?(stmt, idx, v) ?? -1
            } else if let v = val as? Int {
                rc = s.bindInt64?(stmt, idx, Int64(v)) ?? -1
            } else if let v = val as? Bool {
                rc = s.bindInt64?(stmt, idx, v ? 1 : 0) ?? -1
            } else if let v = val as? Double {
                rc = s.bindDouble?(stmt, idx, v) ?? -1
            } else if let v = val as? String {
                rc = v.withCString { cstr in
                    s.bindText?(stmt, idx, cstr, -1, SQLITE_TRANSIENT) ?? -1
                }
            } else if let v = val as? Data {
                if v.isEmpty {
                    let emptySentinel: [UInt8] = [0]
                    rc = emptySentinel.withUnsafeBytes { raw in
                        s.bindBlob?(stmt, idx, raw.baseAddress, 0, SQLITE_TRANSIENT) ?? -1
                    }
                } else {
                    rc = v.withUnsafeBytes { raw in
                        s.bindBlob?(stmt, idx, raw.baseAddress, Int32(raw.count), SQLITE_TRANSIENT) ?? -1
                    }
                }
            } else {
                let str = "\(val!)"
                rc = str.withCString { cstr in
                    s.bindText?(stmt, idx, cstr, -1, SQLITE_TRANSIENT) ?? -1
                }
            }
            if rc != SQLITE_OK { throw currentError(rc) }
        }
    }

    public func execute(sql: String, arguments: StatementArguments = StatementArguments()) throws {
        guard isValid else {
            throw DatabaseError.libraryUnavailable("Database handle escaped read/write scope")
        }
        let s = SQLite3Loader.shared
        guard let prepare = s.prepareV2, let step = s.step, let finalize = s.finalize else {
            throw DatabaseError.libraryUnavailable("libsqlite3.so.0 not loaded")
        }
        var rest: UnsafePointer<CChar>? = nil
        try sql.withCString { cSql in
            var cur = cSql
            while cur.pointee != 0 {
                var stmt: OpaquePointer? = nil
                let rc = prepare(dbPtr, cur, -1, &stmt, &rest)
                if rc != SQLITE_OK { throw currentError(rc) }
                if let stmt = stmt {
                    defer { _ = finalize(stmt) }
                    if !arguments.values.isEmpty {
                        try bind(stmt, arguments: arguments)
                    }
                    var stepRc = step(stmt)
                    while stepRc == SQLITE_ROW { stepRc = step(stmt) }
                    if stepRc != SQLITE_DONE { throw currentError(stepRc) }
                }
                if let r = rest, r != cur { cur = r } else { break }
            }
        }
    }

    public func query(sql: String, arguments: StatementArguments = StatementArguments()) throws -> [Row] {
        guard isValid else {
            throw DatabaseError.libraryUnavailable("Database handle escaped read/write scope")
        }
        let s = SQLite3Loader.shared
        guard let prepare = s.prepareV2, let step = s.step, let finalize = s.finalize else {
            throw DatabaseError.libraryUnavailable("libsqlite3.so.0 not loaded")
        }
        var stmt: OpaquePointer? = nil
        let rc = sql.withCString { cSql in
            prepare(dbPtr, cSql, -1, &stmt, nil)
        }
        if rc != SQLITE_OK { throw currentError(rc) }
        guard let stmt = stmt else { return [] }
        defer { _ = finalize(stmt) }

        try bind(stmt, arguments: arguments)

        let colCount = s.columnCount?(stmt) ?? 0
        var names: [String] = []
        for c in 0..<colCount {
            if let cn = s.columnName?(stmt, c) {
                names.append(String(cString: cn))
            } else {
                names.append("col\(c)")
            }
        }

        var rows: [Row] = []
        while true {
            let stepRc = step(stmt)
            if stepRc == SQLITE_ROW {
                var dict: [String: Any?] = [:]
                for c in 0..<colCount {
                    let name = names[Int(c)]
                    let ctype = s.columnType?(stmt, c) ?? SQLITE_NULL
                    switch ctype {
                    case SQLITE_INTEGER:
                        dict[name] = s.columnInt64?(stmt, c)
                    case SQLITE_FLOAT:
                        dict[name] = s.columnDouble?(stmt, c)
                    case SQLITE_TEXT:
                        if let ptr = s.columnText?(stmt, c) {
                            dict[name] = String(cString: ptr)
                        } else {
                            dict[name] = ""
                        }
                    case SQLITE_BLOB:
                        let len = Int(s.columnBytes?(stmt, c) ?? 0)
                        if let ptr = s.columnBlob?(stmt, c), len > 0 {
                            dict[name] = Data(bytes: ptr, count: len)
                        } else {
                            dict[name] = Data()
                        }
                    default:
                        dict[name] = nil
                    }
                }
                rows.append(Row(columns: dict, columnNames: names))
            } else if stepRc == SQLITE_DONE {
                break
            } else {
                throw currentError(stepRc)
            }
        }
        return rows
    }
}

public final class DatabaseQueue {
    private let lock = NSRecursiveLock()
    private var dbPtr: OpaquePointer?

    public init(path: String = ":memory:") throws {
        let s = SQLite3Loader.shared
        guard let open = s.openV2 else {
            throw DatabaseError.libraryUnavailable("libsqlite3.so.0 not found")
        }
        var ptr: OpaquePointer? = nil
        let rc = path.withCString { cPath in
            open(cPath, &ptr, SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nil)
        }
        guard rc == SQLITE_OK, let validPtr = ptr else {
            let msg = ptr.flatMap { s.errmsg?($0) }.map { String(cString: $0) } ?? "Failed to open SQLite DB"
            if let p = ptr { _ = s.closeV2?(p) }
            throw DatabaseError.sqliteError(code: rc, message: msg)
        }
        self.dbPtr = validPtr
    }

    public convenience init() {
        try! self.init(path: ":memory:")
    }

    deinit {
        if let p = dbPtr {
            _ = SQLite3Loader.shared.closeV2?(p)
        }
    }

    public func read<T>(_ block: (Database) throws -> T) throws -> T {
        lock.lock()
        defer { lock.unlock() }
        guard let p = dbPtr else {
            throw DatabaseError.libraryUnavailable("Database closed")
        }
        let db = Database(dbPtr: p)
        defer { db.invalidate() }
        return try block(db)
    }

    public func write<T>(_ block: (Database) throws -> T) throws -> T {
        lock.lock()
        defer { lock.unlock() }
        guard let p = dbPtr else {
            throw DatabaseError.libraryUnavailable("Database closed")
        }
        let db = Database(dbPtr: p)
        defer { db.invalidate() }
        try db.execute(sql: "BEGIN IMMEDIATE")
        do {
            let result = try block(db)
            try db.execute(sql: "COMMIT")
            return result
        } catch {
            try? db.execute(sql: "ROLLBACK")
            throw error
        }
    }
}
