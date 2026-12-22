"""Export all ORM models for SQLAlchemy metadata & Alembic migrations."""

from app.models.accountability import (
    ActivityCompletion,
    LearningActivity,
    LearningReminder,
    LearningSchedule,
    Notification,
    NotificationPreference,
    RecoveryPlan,
    WeeklyProgressReport,
)
from app.models.analytics import ActivityLog, AIAnalysisRun
from app.models.assessment import Assessment, AssessmentAttempt, AssessmentQuestion
from app.models.career import Career, CareerSkillRequirement
from app.models.certificate import CertificateAuditLog, IssuedCertificate
from app.models.learning import (
    LearningGoal,
    LearningResource,
    LearningRoadmap,
    ResourceSkill,
    RoadmapItem,
)
from app.models.skill import Skill, StudentSkill
from app.models.student import AcademicRecord, AcademicRollRegistry, StudentProfile
from app.models.study_material import (
    MaterialCategory,
    MaterialDownload,
    MaterialPermission,
    MaterialSubject,
    StudyMaterial,
)
from app.models.user import User

__all__ = [
    "User",
    "StudentProfile",
    "AcademicRecord",
    "AcademicRollRegistry",
    "Skill",
    "StudentSkill",
    "Assessment",
    "AssessmentQuestion",
    "AssessmentAttempt",
    "Career",
    "CareerSkillRequirement",
    "IssuedCertificate",
    "CertificateAuditLog",
    "LearningResource",
    "ResourceSkill",
    "LearningRoadmap",
    "RoadmapItem",
    "LearningGoal",
    "AIAnalysisRun",
    "ActivityLog",
    "LearningSchedule",
    "LearningActivity",
    "ActivityCompletion",
    "LearningReminder",
    "Notification",
    "WeeklyProgressReport",
    "NotificationPreference",
    "RecoveryPlan",
    "MaterialCategory",
    "MaterialSubject",
    "StudyMaterial",
    "MaterialPermission",
    "MaterialDownload",
]
