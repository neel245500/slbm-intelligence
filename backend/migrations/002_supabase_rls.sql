-- ====================================================================
-- SLBM INTELLIGENCE: Supabase Row Level Security (RLS) Policies
-- ====================================================================

-- Enable RLS on all sensitive tables
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE client_permissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE portfolio_uploads ENABLE ROW LEVEL SECURITY;
ALTER TABLE client_holdings ENABLE ROW LEVEL SECURITY;
ALTER TABLE opportunities ENABLE ROW LEVEL SECURITY;
ALTER TABLE alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE notification_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- Helper function to get current user role
CREATE OR REPLACE FUNCTION current_user_role()
RETURNS user_role AS $$
    SELECT role FROM profiles WHERE id = auth.uid()::text;
$$ LANGUAGE sql SECURITY DEFINER;

-- 1. PROFILES POLICIES
CREATE POLICY "Users can view their own profile"
    ON profiles FOR SELECT
    USING (id = auth.uid()::text OR current_user_role() IN ('super_admin', 'admin'));

CREATE POLICY "Super Admins can update profiles"
    ON profiles FOR UPDATE
    USING (current_user_role() = 'super_admin' OR id = auth.uid()::text);

-- 2. CLIENTS POLICIES
-- Super Admin and Admin can view all clients; Analysts and Read-only see permitted clients
CREATE POLICY "Users view assigned or all clients"
    ON clients FOR SELECT
    USING (
        current_user_role() IN ('super_admin', 'admin')
        OR id IN (SELECT client_id FROM client_permissions WHERE user_id = auth.uid()::text)
    );

CREATE POLICY "Admins can insert and update clients"
    ON clients FOR ALL
    USING (current_user_role() IN ('super_admin', 'admin'));

-- 3. CLIENT HOLDINGS POLICIES
-- Strict segregation: users can only access holdings for permitted clients
CREATE POLICY "Users view assigned client holdings"
    ON client_holdings FOR SELECT
    USING (
        current_user_role() IN ('super_admin', 'admin')
        OR client_id IN (SELECT client_id FROM client_permissions WHERE user_id = auth.uid()::text)
    );

CREATE POLICY "Analysts and Admins can manage client holdings"
    ON client_holdings FOR ALL
    USING (
        current_user_role() IN ('super_admin', 'admin')
        OR client_id IN (
            SELECT client_id FROM client_permissions 
            WHERE user_id = auth.uid()::text AND permission_level IN ('owner', 'read_write')
        )
    );

-- 4. OPPORTUNITIES POLICIES
CREATE POLICY "Users view assigned client opportunities"
    ON opportunities FOR SELECT
    USING (
        current_user_role() IN ('super_admin', 'admin')
        OR client_id IN (SELECT client_id FROM client_permissions WHERE user_id = auth.uid()::text)
    );

-- 5. ALERTS POLICIES
CREATE POLICY "Users view assigned client alerts"
    ON alerts FOR SELECT
    USING (
        current_user_role() IN ('super_admin', 'admin')
        OR client_id IN (SELECT client_id FROM client_permissions WHERE user_id = auth.uid()::text)
    );

CREATE POLICY "Users update alert read status"
    ON alerts FOR UPDATE
    USING (
        current_user_role() IN ('super_admin', 'admin')
        OR client_id IN (SELECT client_id FROM client_permissions WHERE user_id = auth.uid()::text)
    );

-- Public read for market data (Securities, SLBM Contracts, Settlement Calendar)
ALTER TABLE securities ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read for securities" ON securities FOR SELECT USING (true);

ALTER TABLE slbm_contracts ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read for slbm_contracts" ON slbm_contracts FOR SELECT USING (true);

ALTER TABLE slbm_market_snapshots ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read for slbm_snapshots" ON slbm_market_snapshots FOR SELECT USING (true);

ALTER TABLE underlying_market_snapshots ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read for underlying_snapshots" ON underlying_market_snapshots FOR SELECT USING (true);

ALTER TABLE settlement_calendar ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Public read for settlement_calendar" ON settlement_calendar FOR SELECT USING (true);
