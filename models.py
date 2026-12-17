from dataclasses import dataclass

STATUSES = ["Submitted", "Under Review", "In Progress", "Resolved", "Rejected"]
OPEN = STATUSES[:3]
DEPARTMENTS = ["Computing", "Engineering", "Business", "Student Affairs", "Administration"]
TYPES = ["Complaint", "Suggestion", "General feedback"]


@dataclass
class Student:
    username: str
    department: str


@dataclass
class Staff:
    username: str
    department: str


@dataclass
class Complaint:
    kind: str
    subject: str
    description: str
    service: str = ""


@dataclass
class Category:
    name: str
    keywords: str


@dataclass
class Response:
    author: str
    comment: str


@dataclass
class StatusHistory:
    status: str
    timestamp: str
