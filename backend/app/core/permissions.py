from enum import Enum
from typing import Dict, Set


class RoleName(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    DISASTER_ADMIN = "DISASTER_ADMIN"
    OPERATIONS_MANAGER = "OPERATIONS_MANAGER"
    LOGISTICS_MANAGER = "LOGISTICS_MANAGER"
    INVENTORY_MANAGER = "INVENTORY_MANAGER"
    SUPPLIER = "SUPPLIER"
    DRIVER = "DRIVER"
    RELIEF_COORDINATOR = "RELIEF_COORDINATOR"
    VIEWER = "VIEWER"


class Permission(str, Enum):
    DISASTER_READ = "disaster:read"
    DISASTER_WRITE = "disaster:write"
    REQUEST_READ = "request:read"
    REQUEST_CREATE = "request:create"
    REQUEST_APPROVE = "request:approve"
    INVENTORY_READ = "inventory:read"
    INVENTORY_WRITE = "inventory:write"
    WAREHOUSE_WRITE = "warehouse:write"
    SUPPLIER_READ = "supplier:read"
    SUPPLIER_WRITE = "supplier:write"
    FLEET_READ = "fleet:read"
    FLEET_WRITE = "fleet:write"
    DELIVERY_READ = "delivery:read"
    DELIVERY_WRITE = "delivery:write"
    DELIVERY_GPS_UPDATE = "delivery:gps_update"
    AI_WORKFLOW_RUN = "ai:workflow_run"
    APPROVAL_DECIDE = "approval:decide"
    SIMULATION_RUN = "simulation:run"
    ANALYTICS_READ = "analytics:read"
    USER_MANAGE = "user:manage"
    AUDIT_READ = "audit:read"


ROLE_PERMISSIONS: Dict[RoleName, Set[Permission]] = {
    RoleName.SUPER_ADMIN: set(Permission),
    RoleName.DISASTER_ADMIN: {
        Permission.DISASTER_READ,
        Permission.DISASTER_WRITE,
        Permission.REQUEST_READ,
        Permission.REQUEST_CREATE,
        Permission.REQUEST_APPROVE,
        Permission.INVENTORY_READ,
        Permission.SUPPLIER_READ,
        Permission.FLEET_READ,
        Permission.DELIVERY_READ,
        Permission.AI_WORKFLOW_RUN,
        Permission.APPROVAL_DECIDE,
        Permission.SIMULATION_RUN,
        Permission.ANALYTICS_READ,
        Permission.AUDIT_READ,
    },
    RoleName.OPERATIONS_MANAGER: {
        Permission.DISASTER_READ,
        Permission.DISASTER_WRITE,
        Permission.REQUEST_READ,
        Permission.REQUEST_CREATE,
        Permission.REQUEST_APPROVE,
        Permission.INVENTORY_READ,
        Permission.INVENTORY_WRITE,
        Permission.WAREHOUSE_WRITE,
        Permission.SUPPLIER_READ,
        Permission.SUPPLIER_WRITE,
        Permission.FLEET_READ,
        Permission.FLEET_WRITE,
        Permission.DELIVERY_READ,
        Permission.DELIVERY_WRITE,
        Permission.AI_WORKFLOW_RUN,
        Permission.APPROVAL_DECIDE,
        Permission.SIMULATION_RUN,
        Permission.ANALYTICS_READ,
        Permission.AUDIT_READ,
    },
    RoleName.LOGISTICS_MANAGER: {
        Permission.DISASTER_READ,
        Permission.REQUEST_READ,
        Permission.INVENTORY_READ,
        Permission.SUPPLIER_READ,
        Permission.FLEET_READ,
        Permission.FLEET_WRITE,
        Permission.DELIVERY_READ,
        Permission.DELIVERY_WRITE,
        Permission.DELIVERY_GPS_UPDATE,
        Permission.AI_WORKFLOW_RUN,
        Permission.APPROVAL_DECIDE,
        Permission.SIMULATION_RUN,
        Permission.ANALYTICS_READ,
    },
    RoleName.INVENTORY_MANAGER: {
        Permission.DISASTER_READ,
        Permission.REQUEST_READ,
        Permission.INVENTORY_READ,
        Permission.INVENTORY_WRITE,
        Permission.WAREHOUSE_WRITE,
        Permission.SUPPLIER_READ,
        Permission.SUPPLIER_WRITE,
        Permission.DELIVERY_READ,
        Permission.ANALYTICS_READ,
    },
    RoleName.SUPPLIER: {
        Permission.DISASTER_READ,
        Permission.SUPPLIER_READ,
        Permission.SUPPLIER_WRITE,
        Permission.INVENTORY_READ,
        Permission.DELIVERY_READ,
    },
    RoleName.DRIVER: {
        Permission.DISASTER_READ,
        Permission.FLEET_READ,
        Permission.DELIVERY_READ,
        Permission.DELIVERY_GPS_UPDATE,
    },
    RoleName.RELIEF_COORDINATOR: {
        Permission.DISASTER_READ,
        Permission.REQUEST_READ,
        Permission.REQUEST_CREATE,
        Permission.REQUEST_APPROVE,
        Permission.INVENTORY_READ,
        Permission.SUPPLIER_READ,
        Permission.FLEET_READ,
        Permission.DELIVERY_READ,
        Permission.AI_WORKFLOW_RUN,
        Permission.SIMULATION_RUN,
        Permission.ANALYTICS_READ,
    },
    RoleName.VIEWER: {
        Permission.DISASTER_READ,
        Permission.REQUEST_READ,
        Permission.INVENTORY_READ,
        Permission.SUPPLIER_READ,
        Permission.FLEET_READ,
        Permission.DELIVERY_READ,
        Permission.ANALYTICS_READ,
    },
}


def get_permissions_for_role(role: str) -> Set[Permission]:
    try:
        role_enum = RoleName(role)
        return ROLE_PERMISSIONS.get(role_enum, set())
    except ValueError:
        return set()


def has_permission(role: str, permission: Permission) -> bool:
    return permission in get_permissions_for_role(role)
