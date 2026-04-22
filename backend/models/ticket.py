# backend/models/ticket.py
# ============================================================
# Data Models for Ticket Enrichment Agent
# Pydantic models define the shape and validation rules
# for all data flowing through our system
# ============================================================

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field # type: ignore
import uuid

class HealthResponse(BaseModel):
    """
    Health check response model.
    Returned by GET /health endpoint.
    """
    status              : str
    bedrock_connected   : bool
    rag_index_size      : int
    total_tickets       : int
    version             : str = "1.0.0"
    
# ─────────────────────────────────────────
# ENUMS - Fixed set of allowed values
# ─────────────────────────────────────────

class TicketStatus(str, Enum):
    """
    All possible states a ticket can be in.
    Using Enum means ONLY these values are allowed.
    """
    NEW                 = "new"
    IN_PROGRESS         = "in_progress"
    AWAITING_USER_INPUT = "awaiting_user_input"
    ENRICHED            = "enriched"
    RESOLVED            = "resolved"
    CLOSED              = "closed"


class TicketPriority(str, Enum):
    """
    Priority levels matching ServiceNow values.
    """
    CRITICAL = "1"
    HIGH     = "2"
    MODERATE = "3"
    LOW      = "4"
    PLANNING = "5"


class TicketCategory(str, Enum):
    """
    Common ticket categories.
    """
    SOFTWARE    = "software"
    HARDWARE    = "hardware"
    NETWORK     = "network"
    ACCESS      = "access"
    PERFORMANCE = "performance"
    OTHER       = "other"


# ─────────────────────────────────────────
# MISSING INFO MODEL
# ─────────────────────────────────────────

class MissingInfoItem(BaseModel):
    """
    Represents one missing piece of information
    that the AI agent identified in a ticket.
    
    Example:
        field        = "error_code"
        description  = "Error code helps identify the root cause"
        instructions = "Open the application, note the error code shown"
        required     = True
        example      = "ERR_CONNECTION_REFUSED"
    """
    field       : str           = Field(..., description="Name of missing field")
    description : str           = Field(..., description="Why this info is needed")
    instructions: str           = Field(..., description="How user should gather this")
    required    : bool          = Field(default=True)
    example     : Optional[str] = Field(None, description="Example value")

# When AI analyzes a VPN ticket and finds missing info:
# missing = MissingInfoItem(
#     field        = "error_code",
#     description  = "Error code helps identify the root cause",
#     instructions = "Open VPN app → click Details → note the error code",
#     required     = True,
#     example      = "ERR_CONNECTION_REFUSED"
# )


# ─────────────────────────────────────────
# ENRICHMENT RESULT MODEL
# ─────────────────────────────────────────

class EnrichmentResult(BaseModel):
    """
    The output produced by our AI enrichment agent
    after analyzing a ticket.
    
    This is what AI returns after analyzing
    the ticket + RAG results.
    """
    ticket_id           : str
    missing_fields      : list[MissingInfoItem] = Field(default_factory=list)
    checklist_message   : str   = Field(..., description="Full message sent to user")
    confidence_score    : float = Field(..., ge=0.0, le=1.0)
    suggested_priority  : Optional[TicketPriority] = None
    similar_ticket_ids  : list[str] = Field(default_factory=list)
    kb_article_refs     : list[str] = Field(default_factory=list)
    enrichment_notes    : str   = ""
    created_at          : datetime = Field(default_factory=datetime.utcnow)




# ─────────────────────────────────────────
# CORE TICKET MODEL
# ─────────────────────────────────────────

class Ticket(BaseModel):
    """
    Main ticket model representing a support incident.
    Maps to a ServiceNow incident record.
    """
    # Identity
    id          : str = Field(default_factory=lambda: str(uuid.uuid4()))
    snow_sys_id : Optional[str] = None    # ServiceNow record ID
    snow_number : Optional[str] = None    # e.g. INC0010002

    # Core fields
    title       : str           = Field(..., min_length=5, max_length=300)
    description : str           = Field(..., min_length=10)
    category    : TicketCategory= Field(default=TicketCategory.OTHER)
    priority    : TicketPriority= Field(default=TicketPriority.MODERATE)
    status      : TicketStatus  = Field(default=TicketStatus.NEW)

    # User info
    caller_email: Optional[str] = None
    assigned_to : Optional[str] = None

    # Optional details (often missing in new tickets!)
    application : Optional[str] = None    # Which app is affected
    error_code  : Optional[str] = None    # Specific error code
    error_message:Optional[str] = None    # Error message text
    environment : Optional[str] = None    # OS, browser, version
    steps_to_reproduce: Optional[str] = None
    attachments : list[str]     = Field(default_factory=list)
    tags        : list[str]     = Field(default_factory=list)

    # Enrichment data
    enrichment_result   : Optional[EnrichmentResult] = None
    additional_info     : Optional[str] = None
    is_enriched         : bool = False

    # Timestamps
    created_at  : datetime = Field(default_factory=datetime.utcnow)
    updated_at  : datetime = Field(default_factory=datetime.utcnow)
    resolved_at : Optional[datetime] = None

    class Config:
        use_enum_values = True


# ─────────────────────────────────────────
# REQUEST/RESPONSE MODELS (for API)
# ─────────────────────────────────────────

class TicketCreate(BaseModel):
    """
    Payload when creating a new ticket via API.
    Only required fields — rest are optional.
    """
    title       : str           = Field(..., min_length=5, max_length=300)
    description : str           = Field(..., min_length=10)
    category    : TicketCategory= Field(default=TicketCategory.OTHER)
    priority    : TicketPriority= Field(default=TicketPriority.MODERATE)
    caller_email: Optional[str] = None
    application : Optional[str] = None
    error_code  : Optional[str] = None
    attachments : list[str]     = Field(default_factory=list)
    tags        : list[str]     = Field(default_factory=list)


class TicketUpdate(BaseModel):
    """
    Payload when updating an existing ticket.
    All fields optional — only update what changed.
    """
    title       : Optional[str]             = None
    description : Optional[str]             = None
    status      : Optional[TicketStatus]    = None
    priority    : Optional[TicketPriority]  = None
    application : Optional[str]             = None
    error_code  : Optional[str]             = None
    additional_info: Optional[str]          = None
    assigned_to : Optional[str]             = None


class UserResponse(BaseModel):
    """
    When user responds to the enrichment checklist,
    they submit this payload with the missing info.
    """
    ticket_id       : str
    responses       : dict[str, str] = Field(
        ...,
        description="Map of field name to value provided by user",
        example={"error_code": "ERR_500", "application": "HR Portal"}
    )
    additional_notes: Optional[str] = None
    new_attachments : list[str]     = Field(default_factory=list)


# ─────────────────────────────────────────
# KNOWLEDGE BASE MODEL
# ─────────────────────────────────────────

class KnowledgeBaseArticle(BaseModel):
    """
    A knowledge base article used by the RAG pipeline
    to provide context to the AI agent.
    """
    id              : str   = Field(default_factory=lambda: str(uuid.uuid4()))
    title           : str
    content         : str
    category        : TicketCategory
    required_fields : list[str] = Field(
        default_factory=list,
        description="Fields typically needed to resolve this type of issue"
    )
    tags            : list[str] = Field(default_factory=list)
    created_at      : datetime  = Field(default_factory=datetime.utcnow)


# ─────────────────────────────────────────
# SERVICENOW MAPPING MODEL
# ─────────────────────────────────────────

class ServiceNowIncident(BaseModel):
    """
    Maps raw ServiceNow API response to our clean model.
    ServiceNow returns messy nested objects — this cleans them.
    """
    sys_id              : str
    number              : str
    short_description   : str
    description         : Optional[str]     = None
    state               : str               = "1"
    priority            : str               = "3"
    category            : Optional[str]     = None
    caller_id           : Optional[str]     = None
    assigned_to         : Optional[str]     = None
    work_notes          : Optional[str]     = None
    sys_created_on      : Optional[str]     = None

    def to_ticket(self) -> Ticket:
        """
        Converts ServiceNow incident to our Ticket model.
        This is the bridge between ServiceNow and our system!
        """
        # Map ServiceNow state to our TicketStatus
        state_map = {
            "1": TicketStatus.NEW,
            "2": TicketStatus.IN_PROGRESS,
            "3": TicketStatus.AWAITING_USER_INPUT,
            "6": TicketStatus.RESOLVED,
            "7": TicketStatus.CLOSED
        }

        # Map ServiceNow priority to our TicketPriority
        priority_map = {
            "1": TicketPriority.CRITICAL,
            "2": TicketPriority.HIGH,
            "3": TicketPriority.MODERATE,
            "4": TicketPriority.LOW,
            "5": TicketPriority.PLANNING
        }

        return Ticket(
            snow_sys_id = self.sys_id,
            snow_number = self.number,
            title       = self.short_description,
            description = self.description or self.short_description,
            status      = state_map.get(self.state, TicketStatus.NEW),
            priority    = priority_map.get(self.priority, TicketPriority.MODERATE),
        )