const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

function token() {
  try {
    return JSON.parse(localStorage.getItem('session'))?.token
  } catch {
    return null
  }
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (auth && token()) headers.Authorization = `Bearer ${token()}`
  let res
  try {
    res = await fetch(BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined })
  } catch {
    throw new ApiError('Cannot reach the server. Check your connection and try again.', 0)
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    if (res.status === 401 && auth) window.dispatchEvent(new Event('session-expired'))
    throw new ApiError(data.error || `Request failed (${res.status})`, res.status)
  }
  return data
}

export const api = {
  register: (body) => request('/auth/register', { method: 'POST', body, auth: false }),
  login: (body) => request('/auth/login', { method: 'POST', body, auth: false }),
  stats: () => request('/stats'),
  resumes: () => request('/resumes'),
  resume: (id) => request(`/resumes/${id}`),
  deleteResume: (id) => request(`/resumes/${id}`, { method: 'DELETE' }),
  shortlistResume: (id, shortlisted) =>
    request(`/resumes/${id}/shortlist`, { method: 'PUT', body: { shortlisted } }),
  downloadUrl: (id) => request(`/resumes/${id}/download`),
  rank: (params) => request('/rank?' + new URLSearchParams(params)),
  jobs: () => request('/jobs'),
  createJob: (body) => request('/jobs', { method: 'POST', body }),
  deleteJob: (id) => request(`/jobs/${id}`, { method: 'DELETE' }),
  chat: (message) => request('/chat', { method: 'POST', body: { message } }),
  requestUpload: (body) => request('/upload-url', { method: 'POST', body }),
}

/** Upload a file straight to S3 using the pre-signed POST returned by the API. */
export function uploadToS3(upload, file, onProgress) {
  return new Promise((resolve, reject) => {
    const form = new FormData()
    Object.entries(upload.fields).forEach(([k, v]) => form.append(k, v))
    form.append('file', file) // must be the last field
    const xhr = new XMLHttpRequest()
    xhr.open('POST', upload.url)
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100))
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) return resolve()
      const msg = /<Message>(.*?)<\/Message>/.exec(xhr.responseText)?.[1]
      reject(new ApiError(msg ? `Upload rejected: ${msg}` : 'Upload failed', xhr.status))
    }
    xhr.onerror = () => reject(new ApiError('Upload failed. Check your connection.', 0))
    xhr.send(form)
  })
}
