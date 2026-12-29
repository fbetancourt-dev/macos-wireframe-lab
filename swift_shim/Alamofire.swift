import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

public struct HTTPMethod: RawRepresentable, Equatable, Hashable, Sendable {
    public let rawValue: String
    public init(rawValue: String) { self.rawValue = rawValue }
    public static let get = HTTPMethod(rawValue: "GET")
    public static let post = HTTPMethod(rawValue: "POST")
    public static let put = HTTPMethod(rawValue: "PUT")
    public static let delete = HTTPMethod(rawValue: "DELETE")
    public static let patch = HTTPMethod(rawValue: "PATCH")
    public static let head = HTTPMethod(rawValue: "HEAD")
}

public typealias Parameters = [String: Any]

public struct HTTPHeader: Hashable, Sendable {
    public let name: String
    public let value: String
    public init(name: String, value: String) {
        self.name = name
        self.value = value
    }
}

public struct HTTPHeaders: ExpressibleByDictionaryLiteral, ExpressibleByArrayLiteral, Sendable {
    public var dictionary: [String: String] = [:]

    public init(_ headers: [HTTPHeader] = []) {
        for h in headers { dictionary[h.name] = h.value }
    }

    public init(_ dictionary: [String: String]) {
        self.dictionary = dictionary
    }

    public init(dictionaryLiteral elements: (String, String)...) {
        for (k, v) in elements { dictionary[k] = v }
    }

    public init(arrayLiteral elements: HTTPHeader...) {
        for h in elements { dictionary[h.name] = h.value }
    }
}

public enum AFError: Error, LocalizedError {
    case invalidURL(String)
    case responseValidationFailed(statusCode: Int)
    case responseSerializationFailed(String)
    case transportError(Error)

    public var errorDescription: String? {
        switch self {
        case .invalidURL(let u): return "Invalid URL: \(u)"
        case .responseValidationFailed(let code): return "HTTP status code \(code)"
        case .responseSerializationFailed(let msg): return msg
        case .transportError(let err): return err.localizedDescription
        }
    }
}

public struct AFDataResponse<Success> {
    public let request: URLRequest?
    public let response: HTTPURLResponse?
    public let data: Data?
    public let result: Result<Success, AFError>
    public var value: Success? { try? result.get() }
    public var error: AFError? {
        if case .failure(let e) = result { return e }
        return nil
    }
}

public final class DataRequest {
    private let urlRequest: URLRequest?
    private let initialError: AFError?
    private var acceptableStatusCodes: ClosedRange<Int>?

    init(urlRequest: URLRequest?, error: AFError? = nil) {
        self.urlRequest = urlRequest
        self.initialError = error
    }

    @discardableResult
    public func validate(statusCode: ClosedRange<Int> = 200...299) -> Self {
        self.acceptableStatusCodes = statusCode
        return self
    }

    private func perform(completion: @escaping (URLRequest?, HTTPURLResponse?, Data?, AFError?) -> Void) {
        if let err = initialError {
            DispatchQueue.main.async { completion(self.urlRequest, nil, nil, err) }
            return
        }
        guard let req = urlRequest else {
            DispatchQueue.main.async { completion(nil, nil, nil, .invalidURL("<nil>")) }
            return
        }
        let task = URLSession.shared.dataTask(with: req) { data, response, error in
            let http = response as? HTTPURLResponse
            if let error = error {
                DispatchQueue.main.async { completion(req, http, data, .transportError(error)) }
                return
            }
            if let range = self.acceptableStatusCodes, let status = http?.statusCode, !range.contains(status) {
                DispatchQueue.main.async { completion(req, http, data, .responseValidationFailed(statusCode: status)) }
                return
            }
            DispatchQueue.main.async { completion(req, http, data, nil) }
        }
        task.resume()
    }

    @discardableResult
    public func responseData(completionHandler: @escaping (AFDataResponse<Data>) -> Void) -> Self {
        perform { req, http, data, err in
            let result: Result<Data, AFError>
            if let err = err {
                result = .failure(err)
            } else {
                result = .success(data ?? Data())
            }
            completionHandler(AFDataResponse(request: req, response: http, data: data, result: result))
        }
        return self
    }

    @discardableResult
    public func responseString(encoding: String.Encoding = .utf8, completionHandler: @escaping (AFDataResponse<String>) -> Void) -> Self {
        perform { req, http, data, err in
            let result: Result<String, AFError>
            if let err = err {
                result = .failure(err)
            } else if let d = data, let s = String(data: d, encoding: encoding) {
                result = .success(s)
            } else if data == nil || data?.isEmpty == true {
                result = .success("")
            } else {
                result = .failure(.responseSerializationFailed("Unable to decode string"))
            }
            completionHandler(AFDataResponse(request: req, response: http, data: data, result: result))
        }
        return self
    }

    @discardableResult
    public func responseDecodable<T: Decodable>(of type: T.Type = T.self, decoder: JSONDecoder = JSONDecoder(), completionHandler: @escaping (AFDataResponse<T>) -> Void) -> Self {
        perform { req, http, data, err in
            let result: Result<T, AFError>
            if let err = err {
                result = .failure(err)
            } else if let d = data {
                do {
                    result = .success(try decoder.decode(T.self, from: d))
                } catch {
                    result = .failure(.responseSerializationFailed(error.localizedDescription))
                }
            } else {
                result = .failure(.responseSerializationFailed("Empty response body"))
            }
            completionHandler(AFDataResponse(request: req, response: http, data: data, result: result))
        }
        return self
    }
}

public final class AF {
    @discardableResult
    public static func request(
        _ urlString: String,
        method: HTTPMethod = .get,
        parameters: Parameters? = nil,
        headers: HTTPHeaders? = nil
    ) -> DataRequest {
        guard let url = URL(string: urlString) else {
            return DataRequest(urlRequest: nil, error: .invalidURL(urlString))
        }
        var req = URLRequest(url: url)
        req.httpMethod = method.rawValue
        if let headers = headers {
            for (k, v) in headers.dictionary {
                req.setValue(v, forHTTPHeaderField: k)
            }
        }
        if let params = parameters, !params.isEmpty {
            if method == .get || method == .head || method == .delete {
                var comps = URLComponents(url: url, resolvingAgainstBaseURL: false)
                var q = comps?.queryItems ?? []
                for (k, v) in params {
                    q.append(URLQueryItem(name: k, value: "\(v)"))
                }
                comps?.queryItems = q
                if let finalURL = comps?.url { req.url = finalURL }
            } else {
                do {
                    req.httpBody = try JSONSerialization.data(withJSONObject: params, options: [])
                    if req.value(forHTTPHeaderField: "Content-Type") == nil {
                        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
                    }
                } catch {
                    return DataRequest(urlRequest: req, error: .responseSerializationFailed("Parameter encoding failed: \(error.localizedDescription)"))
                }
            }
        }
        return DataRequest(urlRequest: req)
    }
}
