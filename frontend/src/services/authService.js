import api from './api'

export async function registerUser({ fullName, email, password }) {
  const response = await api.post('/api/auth/register', {
    full_name: fullName,
    email,
    password,
  })
  return response.data
}

export async function loginUser({ email, password }) {
  const response = await api.post('/api/auth/login', {
    email,
    password,
  })
  return response.data
}

export async function logoutUser() {
  const response = await api.post('/api/auth/logout')
  return response.data
}

export async function fetchCurrentUser() {
  const response = await api.get('/api/auth/me')
  return response.data
}

export async function fetchAdminUsers() {
  const response = await api.get('/api/auth/admin/users')
  return response.data
}
