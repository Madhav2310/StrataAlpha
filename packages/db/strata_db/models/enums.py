"""Postgres-backed enums for StrataAlpha."""



import enum





class DocumentSource(str, enum.Enum):

    sec = "sec"

    ir = "ir"

    transcript_vendor = "transcript_vendor"

    news_api = "news_api"

    user_upload = "user_upload"

    market_data_vendor = "market_data_vendor"





class DocumentType(str, enum.Enum):

    ten_k = "10k"

    ten_q = "10q"

    eight_k = "8k"

    proxy = "proxy"

    annual_report = "annual_report"

    press_release = "press_release"

    investor_presentation = "investor_presentation"

    earnings_transcript = "earnings_transcript"

    conference_transcript = "conference_transcript"

    news_article = "news_article"

    research_note = "research_note"

    portfolio_file = "portfolio_file"





class SectionLabel(str, enum.Enum):

    overview = "overview"

    business = "business"

    mda = "mda"

    risk_factors = "risk_factors"

    financial_statements = "financial_statements"

    footnotes = "footnotes"

    guidance = "guidance"

    liquidity = "liquidity"

    capital_allocation = "capital_allocation"

    management_commentary = "management_commentary"

    q_and_a = "q_and_a"

    esg = "esg"

    legal = "legal"

    other = "other"





class WorkflowStatus(str, enum.Enum):

    queued = "queued"

    running = "running"

    completed = "completed"

    failed = "failed"

    cancelled = "cancelled"





class AgentStatus(str, enum.Enum):

    queued = "queued"

    running = "running"

    completed = "completed"

    failed = "failed"

    skipped = "skipped"





class EvidenceRole(str, enum.Enum):

    pro = "pro"

    contra = "contra"

    neutral = "neutral"





class DecisionLabel(str, enum.Enum):

    buy = "buy"

    watch = "watch"

    defer = "defer"

    trim = "trim"

    exit = "exit"

    add = "add"





class PortfolioBenchmarkType(str, enum.Enum):

    index = "index"

    custom_portfolio = "custom_portfolio"

    screen_universe = "screen_universe"


