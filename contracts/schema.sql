-- SonaSetu ledger schema
-- All weights in integer milligrams (_mg)
-- All purity in integer parts per thousand (_ppt, 916 = 22K)
-- All percentages in integer basis points (_bp, 300 = 3.00%)
-- All money in integer paise (_paise)
-- All timestamps in ISO 8601 UTC
-- All IDs are UUID v4

CREATE TABLE parties (
    id UUID PRIMARY KEY,
    role TEXT NOT NULL CHECK (role IN ('jeweller_owner', 'counter_staff', 'karigar', 'karigar_helper', 'refiner', 'customer', 'agent')),
    phone_number TEXT,
    name TEXT NOT NULL,
    language_code TEXT DEFAULT 'en-IN',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE relationships (
    id UUID PRIMARY KEY,
    jeweller_id UUID NOT NULL REFERENCES parties(id),
    karigar_id UUID NOT NULL REFERENCES parties(id),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    UNIQUE(jeweller_id, karigar_id)
);

CREATE TABLE jobs (
    id UUID PRIMARY KEY,
    jeweller_id UUID NOT NULL REFERENCES parties(id),
    karigar_id UUID NOT NULL REFERENCES parties(id),
    customer_id UUID REFERENCES parties(id),
    design_description TEXT,
    design_category TEXT,
    occasion_date DATE,
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'ISSUED', 'IN_PROGRESS', 'RETURNED', 'SETTLING', 'CLOSED', 'DISPUTED')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE scales (
    id UUID PRIMARY KEY,
    jeweller_id UUID NOT NULL REFERENCES parties(id),
    label TEXT,
    resolution_mg INTEGER NOT NULL,
    last_verified_on DATE,
    legal_metrology_ref TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE scale_checks (
    id UUID PRIMARY KEY,
    scale_id UUID NOT NULL REFERENCES scales(id),
    check_weight_mg INTEGER NOT NULL,
    reading_mg INTEGER NOT NULL,
    photo_evidence_id TEXT,
    checked_at TIMESTAMP WITH TIME ZONE NOT NULL,
    checked_by UUID REFERENCES parties(id)
);

CREATE TABLE ledger_entries (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(id),
    jeweller_id UUID NOT NULL REFERENCES parties(id),
    karigar_id UUID NOT NULL REFERENCES parties(id),
    entry_type TEXT NOT NULL CHECK (entry_type IN ('ISSUE', 'RETURN_PIECE', 'RETURN_SCRAP', 'SCRAP_TO_LOT', 'REFINER_CREDIT', 'CORRECTION', 'SETTLEMENT', 'PAYMENT')),
    entry_status TEXT NOT NULL CHECK (entry_status IN ('DRAFT', 'AWAITING_COUNTERPARTY', 'MISMATCH', 'LOCKED')),
    
    -- Weights (integer milligrams)
    gross_mg INTEGER,
    stone_mg INTEGER,
    purity_ppt INTEGER,
    scale_id UUID REFERENCES scales(id),
    
    -- Evidence
    evidence_text TEXT,
    evidence_photo_id TEXT,
    voice_note_id TEXT,
    
    -- Hash chain
    prev_entry_hash TEXT,
    entry_hash TEXT UNIQUE NOT NULL,
    
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    locked_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT no_update CHECK (true),
    CONSTRAINT no_delete CHECK (true)
);

-- Prevent updates and deletes on ledger_entries
CREATE TRIGGER ledger_entries_no_update BEFORE UPDATE ON ledger_entries
FOR EACH ROW RAISE EXCEPTION 'ledger_entries is append-only';

CREATE TRIGGER ledger_entries_no_delete BEFORE DELETE ON ledger_entries
FOR EACH ROW RAISE EXCEPTION 'ledger_entries is append-only';

CREATE TABLE captures (
    id UUID PRIMARY KEY,
    entry_id UUID NOT NULL REFERENCES ledger_entries(id),
    party_id UUID NOT NULL REFERENCES parties(id),
    value_mg INTEGER NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('PHOTO_OCR', 'VOICE', 'TYPED', 'SCALE_DEVICE')),
    evidence_id TEXT,
    scale_id UUID REFERENCES scales(id),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE attestations (
    id UUID PRIMARY KEY,
    entry_id UUID NOT NULL REFERENCES ledger_entries(id),
    party_id UUID NOT NULL REFERENCES parties(id),
    attested_at TIMESTAMP WITH TIME ZONE NOT NULL,
    digital_signature TEXT
);

CREATE TABLE evidence (
    id UUID PRIMARY KEY,
    entry_id UUID NOT NULL REFERENCES ledger_entries(id),
    evidence_type TEXT,
    content BYTEA,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE milestones (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(id),
    milestone_name TEXT NOT NULL,
    planned_date DATE,
    actual_date DATE,
    status TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE scrap_lots (
    id UUID PRIMARY KEY,
    jeweller_id UUID NOT NULL REFERENCES parties(id),
    karigar_id UUID NOT NULL REFERENCES parties(id),
    total_weight_mg INTEGER,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    submitted_to_refiner_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE lot_jobs (
    id UUID PRIMARY KEY,
    lot_id UUID NOT NULL REFERENCES scrap_lots(id),
    job_id UUID NOT NULL REFERENCES jobs(id),
    pending_recoverable_mg INTEGER NOT NULL
);

CREATE TABLE assays (
    id UUID PRIMARY KEY,
    lot_id UUID NOT NULL REFERENCES scrap_lots(id),
    refiner_id UUID NOT NULL REFERENCES parties(id),
    recovered_fine_mg INTEGER NOT NULL,
    refiner_charges_paise INTEGER,
    assay_date DATE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE settlements (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(id),
    jeweller_id UUID NOT NULL REFERENCES parties(id),
    karigar_id UUID NOT NULL REFERENCES parties(id),
    
    settlement_status TEXT NOT NULL CHECK (settlement_status IN ('PROPOSED', 'SIGNED_ONE', 'SIGNED_BOTH', 'DISPUTED', 'CLOSED')),
    settlement_option TEXT CHECK (settlement_option IN ('KARIGAR_RETURNS_METAL', 'DEDUCT_AT_RATE', 'HOLD_FOR_REFINER', 'CARRY_FORWARD')),
    
    -- Amounts in fine gold and money
    labour_paise INTEGER,
    wastage_margin_mg INTEGER,
    excess_mg INTEGER,
    gold_rate_paise_per_g INTEGER,
    gold_rate_source TEXT,
    gold_rate_timestamp TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE payments (
    id UUID PRIMARY KEY,
    settlement_id UUID NOT NULL REFERENCES settlements(id),
    paise_amount INTEGER NOT NULL,
    upi_ref TEXT,
    status TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    confirmed_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE disputes (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(id),
    raised_by UUID NOT NULL REFERENCES parties(id),
    raised_at TIMESTAMP WITH TIME ZONE NOT NULL,
    summary TEXT,
    status TEXT,
    resolved_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE trust_events (
    id UUID PRIMARY KEY,
    party_id UUID NOT NULL REFERENCES parties(id),
    event_type TEXT,
    event_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE agent_runs (
    id UUID PRIMARY KEY,
    agent_name TEXT NOT NULL,
    input_hash TEXT,
    tools_called TEXT[],
    output JSONB,
    approver_id UUID REFERENCES parties(id),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE conversations (
    id UUID PRIMARY KEY,
    party_id UUID NOT NULL REFERENCES parties(id),
    agent_name TEXT,
    pending_confirmation TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

-- Indexes for performance
CREATE INDEX idx_jobs_jeweller ON jobs(jeweller_id);
CREATE INDEX idx_jobs_karigar ON jobs(karigar_id);
CREATE INDEX idx_ledger_entries_job ON ledger_entries(job_id);
CREATE INDEX idx_ledger_entries_hash_chain ON ledger_entries(prev_entry_hash);
CREATE INDEX idx_settlements_job ON settlements(job_id);
CREATE INDEX idx_disputes_job ON disputes(job_id);
CREATE INDEX idx_agent_runs_agent ON agent_runs(agent_name);
CREATE INDEX idx_conversations_party ON conversations(party_id);

-- ============================================================================
-- Row-Level Security (RLS) Policies
-- ============================================================================
-- Enable RLS on sensitive tables as second layer after application-level
-- access control. These policies are enforced at the database level.

ALTER TABLE ledger_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE settlements ENABLE ROW LEVEL SECURITY;
ALTER TABLE captures ENABLE ROW LEVEL SECURITY;
ALTER TABLE attestations ENABLE ROW LEVEL SECURITY;

-- Policy: Jeweller sees only their own ledger entries
CREATE POLICY jeweller_read_own_entries ON ledger_entries
    FOR SELECT
    USING (
        CURRENT_USER_ROLE() = 'jeweller_owner' OR CURRENT_USER_ROLE() = 'counter_staff'
        AND jeweller_id = CURRENT_USER_ID()
    );

-- Policy: Karigar sees all his entries across all jewellers
CREATE POLICY karigar_read_own_entries ON ledger_entries
    FOR SELECT
    USING (
        (CURRENT_USER_ROLE() = 'karigar' OR CURRENT_USER_ROLE() = 'karigar_helper')
        AND karigar_id = CURRENT_USER_ID()
    );

-- Policy: Agent can read all entries (read-only)
CREATE POLICY agent_read_all_entries ON ledger_entries
    FOR SELECT
    USING (CURRENT_USER_ROLE() = 'agent');

-- Policy: Jeweller sees only their own jobs
CREATE POLICY jeweller_read_own_jobs ON jobs
    FOR SELECT
    USING (
        (CURRENT_USER_ROLE() = 'jeweller_owner' OR CURRENT_USER_ROLE() = 'counter_staff')
        AND jeweller_id = CURRENT_USER_ID()
    );

-- Policy: Karigar sees all his jobs across all jewellers
CREATE POLICY karigar_read_own_jobs ON jobs
    FOR SELECT
    USING (
        (CURRENT_USER_ROLE() = 'karigar' OR CURRENT_USER_ROLE() = 'karigar_helper')
        AND karigar_id = CURRENT_USER_ID()
    );

-- Policy: Agent can read all jobs (read-only)
CREATE POLICY agent_read_all_jobs ON jobs
    FOR SELECT
    USING (CURRENT_USER_ROLE() = 'agent');

-- Policy: Only jeweller and karigar can read own settlements
CREATE POLICY settlement_read_own ON settlements
    FOR SELECT
    USING (
        (jeweller_id = CURRENT_USER_ID() OR karigar_id = CURRENT_USER_ID())
        OR CURRENT_USER_ROLE() = 'agent'
    );

-- Policy: Captures readable by entry owner (jeweller/karigar)
CREATE POLICY capture_read_own ON captures
    FOR SELECT
    USING (
        party_id = CURRENT_USER_ID() OR CURRENT_USER_ROLE() = 'agent'
    );

-- Policy: Attestations readable by attesting party or agent
CREATE POLICY attestation_read_own ON attestations
    FOR SELECT
    USING (
        party_id = CURRENT_USER_ID() OR CURRENT_USER_ROLE() = 'agent'
    );
