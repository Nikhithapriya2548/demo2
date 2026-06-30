"""Domain enumerations for ORM columns."""

import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    OPERATOR = "operator"


class OrderStatus(str, enum.Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ON_HOLD = "on_hold"


class OrderPriority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class MachineType(str, enum.Enum):
    EXTRUDER = "extruder"
    STRANDER = "strander"
    ARMORING = "armoring"
    JACKETING = "jacketing"
    CAPSTAN = "capstan"
    TESTER = "tester"
    SPOOLER = "spooler"


class MachineStatus(str, enum.Enum):
    IDLE = "idle"
    RUNNING = "running"
    MAINTENANCE = "maintenance"
    FAULT = "fault"
    OFFLINE = "offline"


class WorkflowStepType(str, enum.Enum):
    EXTRUSION = "extrusion"
    STRANDING = "stranding"
    ARMORING = "armoring"
    JACKETING = "jacketing"
    TESTING = "testing"
    SPOOLING = "spooling"


class WorkflowStepStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"
    REWORK = "rework"
    SCRAPPED = "scrapped"


class WorkflowStepKind(str, enum.Enum):
    PROCESS = "process"
    QUALITY_INSPECTION = "quality_inspection"
    CONDITIONAL = "conditional"
    REWORK = "rework"
    SCRAP = "scrap"
    COMPLETION = "completion"


class WorkflowExecutionStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    SCRAPPED = "scrapped"
    FAILED = "failed"
    ON_HOLD = "on_hold"


class WorkflowStepOutcome(str, enum.Enum):
    PASSED = "passed"
    FAILED = "failed"
    SCRAPPED = "scrapped"
    REWORK_REQUIRED = "rework_required"


class LogLevel(str, enum.Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class SimulationEventType(str, enum.Enum):
    STARTED = "started"
    TICK = "tick"
    NODE_STATE = "node_state"
    METRIC = "metric"
    COMPLETED = "completed"
    ERROR = "error"
    STOPPED = "stopped"


class ReportType(str, enum.Enum):
    PRODUCTION_SUMMARY = "production_summary"
    QUALITY = "quality"
    SIMULATION = "simulation"
    EFFICIENCY = "efficiency"
    DAILY = "daily"


class AlarmSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"
