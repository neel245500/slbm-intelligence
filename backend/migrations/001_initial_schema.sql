-- ====================================================================
-- SLBM INTELLIGENCE: PostgreSQL Production Schema
-- ====================================================================

-- 1. PROFILES & ROLES
CREATE TYPE user_role AS ENUM ('super_admin', 'admin', 'analyst', 'read_only');

CREATE TABLE IF NOT EXISTS profiles (
    id VARCHAR(64) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    company_name VARCHAR(255),
    role user_role NOT NULL DEFAULT 'analyst',
    hashed_password VARCHAR(255),
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    avatar_url VARCHAR(512),
    auth_provider VARCHAR(50) NOT NULL DEFAULT 'email',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_profiles_email ON profiles(email);

-- 2. CLIENTS
CREATE TYPE client_status AS ENUM ('active', 'archived', 'suspended');

CREATE TABLE IF NOT EXISTS clients (
    id VARCHAR(64) PRIMARY KEY,
    client_code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    demat_account_no VARCHAR(100),
    custodian_name VARCHAR(100),
    status client_status NOT NULL DEFAULT 'active',
    approved_lending_limit NUMERIC(15, 2) NOT NULL DEFAULT 100000000.00,
    haircut_preference_pct NUMERIC(5, 2) NOT NULL DEFAULT 10.00,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_clients_code ON clients(client_code);
CREATE INDEX IF NOT EXISTS idx_clients_name ON clients(name);

-- 3. CLIENT PERMISSIONS
CREATE TYPE permission_level AS ENUM ('owner', 'read_write', 'read_only');

CREATE TABLE IF NOT EXISTS client_permissions (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    client_id VARCHAR(64) NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    permission_level permission_level NOT NULL DEFAULT 'read_write',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_client_perm_user ON client_permissions(user_id);
CREATE INDEX IF NOT EXISTS idx_client_perm_client ON client_permissions(client_id);

-- 4. PORTFOLIO UPLOADS & HOLDINGS
CREATE TYPE upload_status AS ENUM ('pending', 'processing', 'completed', 'failed');

CREATE TABLE IF NOT EXISTS portfolio_uploads (
    id VARCHAR(64) PRIMARY KEY,
    uploaded_by VARCHAR(64) REFERENCES profiles(id) ON DELETE SET NULL,
    filename VARCHAR(255) NOT NULL,
    file_format VARCHAR(10) NOT NULL,
    status upload_status NOT NULL DEFAULT 'completed',
    total_rows INT NOT NULL DEFAULT 0,
    valid_rows INT NOT NULL DEFAULT 0,
    error_count INT NOT NULL DEFAULT 0,
    summary_json TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS client_holdings (
    id VARCHAR(64) PRIMARY KEY,
    client_id VARCHAR(64) NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    symbol VARCHAR(50) NOT NULL,
    isin VARCHAR(20),
    quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    available_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    lent_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    average_purchase_price NUMERIC(15, 2) NOT NULL DEFAULT 0,
    last_upload_id VARCHAR(64) REFERENCES portfolio_uploads(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_client_symbol_holding UNIQUE(client_id, symbol)
);

CREATE INDEX IF NOT EXISTS idx_holdings_client ON client_holdings(client_id);
CREATE INDEX IF NOT EXISTS idx_holdings_symbol ON client_holdings(symbol);

CREATE TABLE IF NOT EXISTS holding_history (
    id VARCHAR(64) PRIMARY KEY,
    upload_id VARCHAR(64) NOT NULL REFERENCES portfolio_uploads(id) ON DELETE CASCADE,
    client_id VARCHAR(64) NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    symbol VARCHAR(50) NOT NULL,
    isin VARCHAR(20),
    prev_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    new_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    change_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    prev_available_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    new_available_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    recorded_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 5. SECURITIES & SLBM MARKET DATA
CREATE TABLE IF NOT EXISTS securities (
    symbol VARCHAR(50) PRIMARY KEY,
    isin VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    sector VARCHAR(100),
    series VARCHAR(10) NOT NULL DEFAULT 'EQ',
    is_slbm_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    lot_size INT NOT NULL DEFAULT 1,
    tick_size NUMERIC(5, 2) NOT NULL DEFAULT 0.05,
    fno_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS slbm_contracts (
    contract_id VARCHAR(100) PRIMARY KEY,
    symbol VARCHAR(50) NOT NULL REFERENCES securities(symbol) ON DELETE CASCADE,
    contract_series VARCHAR(10) NOT NULL DEFAULT 'B',
    contract_month VARCHAR(20) NOT NULL,
    expiry_date DATE NOT NULL,
    settlement_date DATE NOT NULL,
    first_leg_settlement_date DATE,
    reverse_leg_settlement_date DATE,
    corporate_action_flag VARCHAR(255),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS slbm_market_snapshots (
    id VARCHAR(64) PRIMARY KEY,
    contract_id VARCHAR(100) NOT NULL REFERENCES slbm_contracts(contract_id) ON DELETE CASCADE,
    symbol VARCHAR(50) NOT NULL REFERENCES securities(symbol) ON DELETE CASCADE,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    best_bid_price NUMERIC(12, 2) NOT NULL DEFAULT 0,
    best_bid_qty NUMERIC(15, 2) NOT NULL DEFAULT 0,
    best_offer_price NUMERIC(12, 2) NOT NULL DEFAULT 0,
    best_offer_qty NUMERIC(15, 2) NOT NULL DEFAULT 0,
    ltp NUMERIC(12, 2) NOT NULL DEFAULT 0,
    spread NUMERIC(12, 2) NOT NULL DEFAULT 0,
    spread_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
    open_positions NUMERIC(15, 2) NOT NULL DEFAULT 0,
    volume NUMERIC(15, 2) NOT NULL DEFAULT 0,
    turnover NUMERIC(18, 2) NOT NULL DEFAULT 0,
    annualised_yield NUMERIC(8, 2) NOT NULL DEFAULT 0,
    is_simulated BOOLEAN NOT NULL DEFAULT FALSE,
    data_source VARCHAR(50) NOT NULL DEFAULT 'NSE_REPORT'
);

CREATE INDEX IF NOT EXISTS idx_slbm_snap_symbol_time ON slbm_market_snapshots(symbol, timestamp);

CREATE TABLE IF NOT EXISTS underlying_market_snapshots (
    id VARCHAR(64) PRIMARY KEY,
    symbol VARCHAR(50) NOT NULL REFERENCES securities(symbol) ON DELETE CASCADE,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    prev_close NUMERIC(12, 2) NOT NULL DEFAULT 0,
    current_ltp NUMERIC(12, 2) NOT NULL DEFAULT 0,
    change_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
    volume NUMERIC(18, 2) NOT NULL DEFAULT 0,
    day_high NUMERIC(12, 2) NOT NULL DEFAULT 0,
    day_low NUMERIC(12, 2) NOT NULL DEFAULT 0,
    is_simulated BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS settlement_calendar (
    id VARCHAR(64) PRIMARY KEY,
    settlement_date DATE NOT NULL,
    contract_series VARCHAR(10) NOT NULL DEFAULT 'B',
    contract_month VARCHAR(20) NOT NULL,
    cycle_type VARCHAR(50) NOT NULL DEFAULT 'T+1_REGULAR',
    holiday_flag BOOLEAN NOT NULL DEFAULT FALSE,
    corporate_action_details TEXT,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 6. LIQUIDITY & OPPORTUNITIES
CREATE TYPE liquidity_category AS ENUM ('HIGH', 'MEDIUM', 'LOW');
CREATE TYPE opportunity_status AS ENUM ('active', 'expired', 'executed', 'dismissed');

CREATE TABLE IF NOT EXISTS liquidity_metrics (
    id VARCHAR(64) PRIMARY KEY,
    symbol VARCHAR(50) NOT NULL,
    contract_id VARCHAR(100),
    score NUMERIC(5, 2) NOT NULL DEFAULT 0,
    category liquidity_category NOT NULL DEFAULT 'MEDIUM',
    demand_strength NUMERIC(5, 2) NOT NULL DEFAULT 0,
    supply_strength NUMERIC(5, 2) NOT NULL DEFAULT 0,
    spread_quality NUMERIC(5, 2) NOT NULL DEFAULT 0,
    breakdown_json TEXT,
    calculated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS opportunities (
    id VARCHAR(64) PRIMARY KEY,
    client_id VARCHAR(64) NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    symbol VARCHAR(50) NOT NULL REFERENCES securities(symbol) ON DELETE CASCADE,
    contract_id VARCHAR(100) NOT NULL REFERENCES slbm_contracts(contract_id) ON DELETE CASCADE,
    client_available_qty NUMERIC(15, 4) NOT NULL DEFAULT 0,
    suggested_lending_qty NUMERIC(15, 4) NOT NULL DEFAULT 0,
    lending_fee NUMERIC(12, 2) NOT NULL DEFAULT 0,
    best_bid_price NUMERIC(12, 2) NOT NULL DEFAULT 0,
    best_offer_price NUMERIC(12, 2) NOT NULL DEFAULT 0,
    underlying_ltp NUMERIC(12, 2) NOT NULL DEFAULT 0,
    underlying_change_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
    annualised_yield NUMERIC(8, 2) NOT NULL DEFAULT 0,
    expected_gross_income NUMERIC(15, 2) NOT NULL DEFAULT 0,
    estimated_net_income NUMERIC(15, 2) NOT NULL DEFAULT 0,
    liquidity_score NUMERIC(5, 2) NOT NULL DEFAULT 0,
    liquidity_category liquidity_category NOT NULL DEFAULT 'MEDIUM',
    status opportunity_status NOT NULL DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_client_contract_opp UNIQUE(client_id, contract_id)
);

CREATE INDEX IF NOT EXISTS idx_opp_client_status ON opportunities(client_id, status);

CREATE TABLE IF NOT EXISTS executed_lending_transactions (
    id VARCHAR(64) PRIMARY KEY,
    client_id VARCHAR(64) NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    symbol VARCHAR(50) NOT NULL,
    contract_id VARCHAR(100) NOT NULL,
    lent_quantity NUMERIC(15, 4) NOT NULL DEFAULT 0,
    lending_fee NUMERIC(12, 2) NOT NULL DEFAULT 0,
    transaction_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    recall_date TIMESTAMP WITH TIME ZONE,
    gross_income NUMERIC(15, 2) NOT NULL DEFAULT 0,
    net_income NUMERIC(15, 2) NOT NULL DEFAULT 0,
    status VARCHAR(50) NOT NULL DEFAULT 'ACTIVE',
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 7. ALERTS & NOTIFICATIONS
CREATE TYPE alert_severity AS ENUM ('LEVEL_1', 'LEVEL_2', 'LEVEL_3', 'INFO');
CREATE TYPE alert_type AS ENUM ('PRICE_MOVEMENT', 'SERIES_B', 'LIQUIDITY', 'EXPIRY');
CREATE TYPE movement_direction AS ENUM ('UP', 'DOWN', 'FLAT');

CREATE TABLE IF NOT EXISTS alerts (
    id VARCHAR(64) PRIMARY KEY,
    client_id VARCHAR(64) NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    symbol VARCHAR(50) NOT NULL,
    alert_type alert_type NOT NULL DEFAULT 'PRICE_MOVEMENT',
    severity alert_severity NOT NULL DEFAULT 'LEVEL_1',
    client_holdings NUMERIC(15, 4) NOT NULL DEFAULT 0,
    available_shares NUMERIC(15, 4) NOT NULL DEFAULT 0,
    prev_close NUMERIC(12, 2) NOT NULL DEFAULT 0,
    current_underlying_ltp NUMERIC(12, 2) NOT NULL DEFAULT 0,
    movement_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
    movement_direction movement_direction NOT NULL DEFAULT 'UP',
    slbm_ltp NUMERIC(12, 2) NOT NULL DEFAULT 0,
    best_bid NUMERIC(12, 2) NOT NULL DEFAULT 0,
    best_offer NUMERIC(12, 2) NOT NULL DEFAULT 0,
    spread_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
    annualised_yield NUMERIC(8, 2) NOT NULL DEFAULT 0,
    volume NUMERIC(15, 2) NOT NULL DEFAULT 0,
    open_positions NUMERIC(15, 2) NOT NULL DEFAULT 0,
    liquidity_score NUMERIC(5, 2) NOT NULL DEFAULT 0,
    contract_series VARCHAR(10) NOT NULL DEFAULT 'B',
    contract_expiry DATE,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    notified_telegram BOOLEAN NOT NULL DEFAULT FALSE,
    notified_email BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_alerts_client_unread ON alerts(client_id, is_read);
CREATE INDEX IF NOT EXISTS idx_alerts_created_desc ON alerts(created_at DESC);

CREATE TABLE IF NOT EXISTS notification_preferences (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) UNIQUE NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    telegram_bot_token VARCHAR(255),
    telegram_chat_id VARCHAR(100),
    telegram_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    email_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    min_alert_level alert_severity NOT NULL DEFAULT 'LEVEL_1',
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) REFERENCES profiles(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id VARCHAR(100),
    details_json TEXT,
    ip_address VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_logs(created_at DESC);
