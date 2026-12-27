export class ApiError extends Error {
  readonly code: string
  readonly status: number

  constructor(code: string, message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export interface ApiRequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  body?: unknown
  token?: string | null
}

export function buildRequestHeaders(token: string | null | undefined, hasBody: boolean): Record<string, string> {
  const headers: Record<string, string> = {}
  if (hasBody) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

export async function readApiError(response: Response): Promise<ApiError> {
  const payload: unknown = await response.json().catch(() => null)
  const errorBody = (payload as { error?: { code?: string; message?: string } } | null)?.error
  if (errorBody?.message) {
    return new ApiError(errorBody.code ?? 'UNKNOWN', errorBody.message, response.status)
  }
  const fallbackMessage =
    response.status === 422
      ? 'Some details are not valid. Please check the form.'
      : `The server could not complete the request (${response.status}).`
  return new ApiError('UNKNOWN', fallbackMessage, response.status)
}

export async function apiRequest<ResponseBody>(path: string, options: ApiRequestOptions = {}): Promise<ResponseBody> {
  const { method = 'GET', body, token } = options
  const response = await fetch(path, {
    method,
    headers: buildRequestHeaders(token, body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) throw await readApiError(response)
  return (await response.json()) as ResponseBody
}
