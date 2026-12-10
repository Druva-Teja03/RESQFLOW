# RESQFLOW Security Architecture

- **Authentication**: Passwords hashed with `bcrypt` (cost 12). Short-lived JWT access tokens (60 min) paired with refresh tokens.
- **Backend RBAC**: Every sensitive endpoint enforces `Permission` checks derived from the authenticated user's database `role` (`SUPER_ADMIN`, `DISASTER_ADMIN`, `OPERATIONS_MANAGER`, `LOGISTICS_MANAGER`, `INVENTORY_MANAGER`, `SUPPLIER`, `DRIVER`, `RELIEF_COORDINATOR`, `VIEWER`). Frontend role values are never trusted.
- **Demo Account Hygiene**: Seeded demo accounts exclude `SUPER_ADMIN` from public demo listings.
- **Inventory & Financial Safeguards**: Database `CHECK` constraints and transactional validation prevent negative stock. Supplier orders are created as `PROPOSED` and require explicit operator confirmation.
- **Auditability**: Key actions (`USER_LOGIN`, `DISASTER_CREATED`, `INVENTORY_*`, `APPROVAL_APPROVED`, etc.) are recorded in `audit_logs`.
- **Secrets**: `.env` files are gitignored; `.env.example` files contain placeholders only.
