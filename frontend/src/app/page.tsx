"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Sidebar, NavTab } from "@/components/Sidebar";
import { Header } from "@/components/Header";
import { LendingCalculatorModal } from "@/components/LendingCalculatorModal";
import { OverviewView } from "@/components/views/OverviewView";
import { ClientsView } from "@/components/views/ClientsView";
import { UploadView } from "@/components/views/UploadView";
import { HoldingsView } from "@/components/views/HoldingsView";
import { MarketWatchView } from "@/components/views/MarketWatchView";
import { OpportunityScannerView } from "@/components/views/OpportunityScannerView";
import { SeriesBScannerView } from "@/components/views/SeriesBScannerView";
import { LiquidityAnalyzerView } from "@/components/views/LiquidityAnalyzerView";
import { CalendarView } from "@/components/views/CalendarView";
import { AlertsView } from "@/components/views/AlertsView";
import { ReportsView } from "@/components/views/ReportsView";
import { UserManagementView } from "@/components/views/UserManagementView";
import { SettingsView } from "@/components/views/SettingsView";
import { api, getToken, setToken, setCurrentUser, getCurrentUser } from "@/lib/api";

export default function TerminalHome() {
  const router = useRouter();
  const [currentUser, setUserState] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<NavTab>("overview");
  const [clients, setClients] = useState<any[]>([]);
  const [selectedClientId, setSelectedClientId] = useState<string>("");
  const [unreadAlertsCount, setUnreadAlertsCount] = useState<number>(0);

  // Calculator modal state
  const [calcOpen, setCalcOpen] = useState(false);
  const [calcParams, setCalcParams] = useState({
    symbol: "COFORGE",
    quantity: 50000,
    fee: 25.0,
    price: 2025.0,
  });

  useEffect(() => {
    initAuthAndData();
  }, []);

  const initAuthAndData = async () => {
    let token = getToken();
    if (!token) {
      // Auto-authenticate with seed institutional admin for seamless immediate experience
      try {
        const authRes = await api.login({
          email: "admin@slbm.terminal",
          password: "Admin@123",
        });
        setToken(authRes.access_token);
        setCurrentUser(authRes.user);
        setUserState(authRes.user);
      } catch (err) {
        router.push("/login");
        return;
      }
    } else {
      const u = getCurrentUser();
      setUserState(u);
    }

    // Load initial data
    try {
      const clientList = await api.listClients();
      setClients(clientList);

      const alertList = await api.listAlerts({ is_read: false });
      setUnreadAlertsCount(alertList.length);
    } catch (e) {
      console.error(e);
    }
  };

  const handleOpenCalculator = (sym = "COFORGE", fee = 25.0, ltp = 2025.0) => {
    setCalcParams({
      symbol: sym,
      quantity: 50000,
      fee: fee,
      price: ltp,
    });
    setCalcOpen(true);
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#070B14] text-[#F1F5F9]">
      {/* 13-Module Institutional Sidebar */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        currentUser={currentUser}
        unreadAlertsCount={unreadAlertsCount}
      />

      {/* Main Terminal Viewport */}
      <div className="flex-1 flex flex-col h-screen overflow-hidden min-w-0">
        {/* Top Header Bar */}
        <Header
          onOpenCalculator={() => handleOpenCalculator()}
          selectedClientId={selectedClientId}
          setSelectedClientId={setSelectedClientId}
          clients={clients}
          unreadAlertsCount={unreadAlertsCount}
          onNavigateToAlerts={() => setActiveTab("alerts")}
        />

        {/* Scrollable Main Content */}
        <main className="flex-1 overflow-y-auto p-6 bg-[#070B14]">
          {activeTab === "overview" && (
            <OverviewView
              onOpenCalculator={handleOpenCalculator}
              onNavigate={(tab) => setActiveTab(tab)}
            />
          )}

          {activeTab === "clients" && (
            <ClientsView
              onSelectClient={(id) => {
                setSelectedClientId(id);
                setActiveTab("holdings");
              }}
            />
          )}

          {activeTab === "upload" && (
            <UploadView
              onUploadComplete={() => {
                api.listClients().then((c) => setClients(c));
              }}
            />
          )}

          {activeTab === "holdings" && (
            <HoldingsView
              selectedClientId={selectedClientId}
              onOpenCalculator={handleOpenCalculator}
            />
          )}

          {activeTab === "market_watch" && (
            <MarketWatchView onOpenCalculator={handleOpenCalculator} />
          )}

          {activeTab === "opportunity_scanner" && (
            <OpportunityScannerView
              selectedClientId={selectedClientId}
              onOpenCalculator={handleOpenCalculator}
            />
          )}

          {activeTab === "series_b" && (
            <SeriesBScannerView onOpenCalculator={handleOpenCalculator} />
          )}

          {activeTab === "liquidity" && <LiquidityAnalyzerView />}

          {activeTab === "calendar" && (
            <CalendarView onOpenCalculator={handleOpenCalculator} />
          )}

          {activeTab === "alerts" && <AlertsView selectedClientId={selectedClientId} />}

          {activeTab === "reports" && <ReportsView selectedClientId={selectedClientId} />}

          {activeTab === "users" && <UserManagementView currentUser={currentUser} />}

          {activeTab === "settings" && <SettingsView />}
        </main>
      </div>

      {/* Global Institutional Lending Income Calculator Modal */}
      <LendingCalculatorModal
        isOpen={calcOpen}
        onClose={() => setCalcOpen(false)}
        initialSymbol={calcParams.symbol}
        initialQuantity={calcParams.quantity}
        initialFee={calcParams.fee}
        initialPrice={calcParams.price}
      />
    </div>
  );
}
