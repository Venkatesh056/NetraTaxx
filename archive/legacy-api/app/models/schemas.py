"""
Pydantic Models for NETRA TAX API
Request/Response schemas for all endpoints
"""

from pydantic import BaseModel, Field, EmailStr
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class RiskLevel(str, Enum):
    """Risk level enum"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class UserRole(str, Enum):
    """User role enum"""
    ADMIN = "admin"
    AUDITOR = "auditor"
    GST_OFFICER = "gst_officer"
    ANALYST = "analyst"
    VIEWER = "viewer"


class UploadStatus(str, Enum):
    """Upload status enum"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================================
# Authentication Models
# ============================================================================

class LoginRequest(BaseModel):
    """Login request"""
    username: str
    password: str


class LoginResponse(BaseModel):
    """Login response"""
    access_token: str
    refresh_token: Optional[str]
    token_type: str = "bearer"
    expires_in: int
    user: Dict


class SignupRequest(BaseModel):
    """User signup request"""
    username: str
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.ANALYST


class UserResponse(BaseModel):
    """User response"""
    id: int
    username: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


# ============================================================================
# File Upload Models
# ============================================================================

class FileUploadRequest(BaseModel):
    """File upload request metadata"""
    file_type: str = Field(..., description="'invoice' or 'company'")
    description: Optional[str] = None


class FileUploadResponse(BaseModel):
    """File upload response"""
    success: bool
    file_id: str
    filename: str
    rows_processed: int
    rows_valid: int
    rows_errors: int
    data_hash: str
    message: str
    validation_report: Dict


class ValidationError(BaseModel):
    """Validation error"""
    field: str
    error: str
    row_number: Optional[int] = None


# ============================================================================
# Fraud Detection Models
# ============================================================================

class FraudScoreResponse(BaseModel):
    """Fraud score response"""
    entity_id: str
    fraud_score: float = Field(..., ge=0, le=100, description="0-100 fraud probability")
    risk_level: RiskLevel
    reasons: List[str]
    connected_entities: List[Dict]
    pattern_flags: List[str]
    confidence: float = Field(..., ge=0, le=1)
    evidence: Dict


class NodeRiskResponse(BaseModel):
    """Node risk response"""
    entity_id: str
    risk_score: float = Field(..., ge=0, le=1)
    risk_level: RiskLevel
    factors: List[str]


class InvoiceRiskRequest(BaseModel):
    """Invoice risk request"""
    invoice_id: str
    invoice_number: Optional[str] = None
    supplier_gstin: Optional[str] = None
    buyer_gstin: Optional[str] = None
    amount: Optional[float] = None


class InvoiceRiskResponse(BaseModel):
    """Invoice risk response"""
    invoice_id: str
    fraud_score: float
    risk_level: RiskLevel
    supplier_risk: float
    buyer_risk: float
    reasons: List[str]
    pattern_flags: List[str]
    confidence: float


# ============================================================================
# Network Analysis Models
# ============================================================================

class NetworkMetrics(BaseModel):
    """Network metrics"""
    in_degree: int
    out_degree: int
    predecessors_count: int
    successors_count: int
    clustering_coefficient: float


class PatternAnalysis(BaseModel):
    """Pattern analysis results"""
    circular_trades: List[List[int]]
    high_degree_nodes: Dict
    fraud_rings: List[List[int]]
    chain_analysis: Dict
    clustering_coefficient: float


class NetworkAnalysisResponse(BaseModel):
    """Network analysis response"""
    node_id: int
    node_risk: Dict
    network_metrics: NetworkMetrics
    patterns: PatternAnalysis
    connected_entities: Dict


class FraudExplanationResponse(BaseModel):
    """Fraud explanation response"""
    entity_id: str
    fraud_probability: float
    risk_level: RiskLevel
    primary_reasons: List[str]
    network_context: Dict
    pattern_analysis: Dict
    confidence_score: float
    recommendations: List[str]


# ============================================================================
# Graph Visualization Models
# ============================================================================

class Node(BaseModel):
    """Graph node"""
    id: int
    label: str
    risk_score: float
    risk_level: RiskLevel
    size: float = 15
    color: str


class Edge(BaseModel):
    """Graph edge"""
    source: int
    target: int
    weight: float
    label: Optional[str] = None
    color: str = "#999"


class GraphVisualizationResponse(BaseModel):
    """Graph visualization response"""
    nodes: List[Node]
    edges: List[Edge]
    stats: Dict


# ============================================================================
# Report Generation Models
# ============================================================================

class ReportGenerationRequest(BaseModel):
    """Report generation request"""
    entity_ids: List[str] = Field(..., min_items=1)
    report_type: str = Field(default="fraud_summary", description="fraud_summary, audit, compliance")
    include_graphs: bool = True
    include_recommendations: bool = True


class ReportGenerationResponse(BaseModel):
    """Report generation response"""
    success: bool
    report_id: str
    report_url: str
    generated_at: datetime
    file_size: int
    pages: int


# ============================================================================
# Company Search Models
# ============================================================================

class CompanySearchRequest(BaseModel):
    """Company search request"""
    query: str
    search_type: str = Field(default="gstin", description="gstin, name, director")
    limit: int = Field(default=10, ge=1, le=100)


class CompanySearchResult(BaseModel):
    """Company search result"""
    gstin: str
    name: str
    director_name: str
    location: str
    fraud_score: float
    risk_level: RiskLevel
    transaction_count: int


class CompanySearchResponse(BaseModel):
    """Company search response"""
    query: str
    total_results: int
    results: List[CompanySearchResult]


# ============================================================================
# Invoice Search Models
# ============================================================================

class InvoiceSearchRequest(BaseModel):
    """Invoice search request"""
    invoice_number: Optional[str] = None
    supplier_gstin: Optional[str] = None
    buyer_gstin: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    limit: int = Field(default=10, ge=1, le=100)


class InvoiceSearchResult(BaseModel):
    """Invoice search result"""
    invoice_number: str
    supplier_gstin: str
    buyer_gstin: str
    amount: float
    date: datetime
    fraud_score: float
    risk_level: RiskLevel
    status: str


class InvoiceSearchResponse(BaseModel):
    """Invoice search response"""
    total_results: int
    results: List[InvoiceSearchResult]


# ============================================================================
# System & Health Models
# ============================================================================

class SystemHealthResponse(BaseModel):
    """System health response"""
    status: str = "healthy"
    timestamp: datetime
    uptime_seconds: int
    db_status: str
    model_status: str
    last_update: Optional[datetime]
    version: str


class ModelInfoResponse(BaseModel):
    """Model info response"""
    model_name: str
    model_version: str
    framework: str
    input_shape: List[int]
    output_shape: List[int]
    parameters: int
    trained_on_samples: int
    accuracy_train: float
    accuracy_val: float
    accuracy_test: float
    last_updated: datetime


class SystemConfigResponse(BaseModel):
    """System config response"""
    environment: str
    debug_mode: bool
    high_risk_threshold: float
    medium_risk_threshold: float
    low_risk_threshold: float
    max_upload_size_mb: int
    supported_file_types: List[str]
    api_version: str


# ============================================================================
# Batch Processing Models
# ============================================================================

class BatchProcessingRequest(BaseModel):
    """Batch processing request"""
    file_ids: List[str]
    analysis_type: str = Field(default="full", description="full, fraud_only, pattern_only")


class BatchProcessingResponse(BaseModel):
    """Batch processing response"""
    batch_id: str
    status: UploadStatus
    total_files: int
    processed_files: int
    failed_files: int
    results: Dict


# ============================================================================
# Alert & Notification Models
# ============================================================================

class AlertConfiguration(BaseModel):
    """Alert configuration"""
    alert_type: str
    enabled: bool
    threshold: Optional[float] = None
    recipients: List[str]


class AlertResponse(BaseModel):
    """Alert response"""
    alert_id: str
    alert_type: str
    severity: RiskLevel
    message: str
    entity_ids: List[str]
    created_at: datetime


# ============================================================================
# Audit Log Models
# ============================================================================

class AuditLogEntry(BaseModel):
    """Audit log entry"""
    id: int
    user_id: int
    action: str
    entity_type: str
    entity_id: str
    changes: Dict
    ip_address: str
    timestamp: datetime


# ============================================================================
# Pagination Models
# ============================================================================

class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)
    sort_by: str = "created_at"
    sort_order: str = Field(default="desc", description="asc or desc")


class PaginatedResponse(BaseModel):
    """Paginated response"""
    total_count: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool
    items: List[Any]
