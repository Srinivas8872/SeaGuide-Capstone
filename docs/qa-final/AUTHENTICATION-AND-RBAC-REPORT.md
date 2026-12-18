# Authentication and RBAC Report

- **Execution Date:** 2026-12-17
- **Overall Status:** **PASS**

## Verified Controls

| Check | Evidence Source | Status |
|---|---|---|
| Employee-only public registration (`UserRole.EMPLOYEE` forced) | `test_auth.py::test_register_prevents_self_assigned_hr_or_admin_role` | **PASS** |
| Duplicate email rejection | `test_auth.py::test_register_duplicate_email_rejected` | **PASS** |
| Password hashing (bcrypt, never plaintext) | `test_auth.py::test_password_is_hashed_in_database` | **PASS** |
| Role-based login via Bearer token & HttpOnly cookie | `test_auth.py::test_login_success_and_protected_me_via_bearer_and_cookie` | **PASS** |
| Invalid password & expired JWT rejection | `test_auth.py::test_login_invalid_password_rejected`, `test_jwt_validation_and_expired_token_rejection` | **PASS** |
| Logout clears auth cookies & enforces CSRF | `test_auth.py::test_logout_csrf_and_cookie_clearing` | **PASS** |
| Initial Admin bootstrap & RBAC | `test_bootstrap.py::test_initial_admin_bootstrap_login_jwt_and_rbac` | **PASS** |
| HR provisioning & Admin-only separation | `test_role_auth_and_hr_provisioning.py` | **PASS** |
| Cross-module Employee/HR/Admin matrix | `test_security_and_integration.py` | **PASS** |
| UI Admin/HR/Employee login & `/admin` route guard for Employee | `tests/e2e/test_e2e_workflows.py` (Admin, HR, and Employee login + `/admin` redirect passed) | **PASS** |
