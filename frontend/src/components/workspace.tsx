"use client";

import { useEffect, useState } from "react";
import { ChartNoAxesCombined, ListChecks, ShieldCheck, Wallet } from "lucide-react";
import { Simulator } from "@/components/user-simulator/simulator";
import { RiskOps } from "@/components/risk-ops/queue";
import { Dashboard } from "@/components/dashboard/dashboard";
import { api, type HealthResponse } from "@/lib/api";
import { providerLabels } from "@/lib/presentation";

const views = [
  { id: "simulator", label: "Mô phỏng", icon: Wallet },
  { id: "risk-ops", label: "Risk Ops", icon: ListChecks },
  { id: "dashboard", label: "Dashboard", icon: ChartNoAxesCombined },
] as const;
type View = typeof views[number]["id"];

export function Workspace() {
  const [view, setView] = useState<View>("simulator");
  const [caseId, setCaseId] = useState<string | null>(null);
  const [connection, setConnection] = useState<"pending" | "ready" | "unavailable">("pending");
  const [provider, setProvider] = useState<HealthResponse["provider"] | null>(null);

  useEffect(() => {
    const readView = () => {
      const match = views.find((item) => `#${item.id}` === window.location.hash);
      if (match) setView(match.id);
      else if (!window.location.hash) setView("simulator");
    };
    readView();
    window.addEventListener("hashchange", readView);
    return () => window.removeEventListener("hashchange", readView);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const check = () => {
      api.health(controller.signal).then((info) => {
        if (controller.signal.aborted) return;
        setProvider(info.provider);
        setConnection("ready");
      }, () => {
        if (!controller.signal.aborted) setConnection("unavailable");
      });
    };
    check();
    const timer = window.setInterval(check, 10000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, []);

  function navigate(target: View, selectedCase: string | null = null) {
    setView(target);
    setCaseId(selectedCase);
    if (window.location.hash !== `#${target}`) window.history.pushState(null, "", `#${target}`);
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  return (
    <>
      <a className="skip-link" href="#main-content">Đến nội dung chính</a>
      <div className="topbar">
        <div className="topbar-inner">
          <button type="button" className="brand" onClick={() => navigate("simulator")} aria-label="Transfer Lens – Trang mô phỏng">
            <span className="brand-icon"><ShieldCheck size={22} /></span>
            <span><strong>Transfer Lens</strong><small>AI Transfer Guard</small></span>
          </button>
          <nav className="view-nav" aria-label="Khu vực làm việc">{views.map(({ id, label, icon: Icon }) => (
            <button type="button" key={id} aria-current={view === id ? "page" : undefined} onClick={() => navigate(id)}>
              <Icon size={17} /><span>{label}</span>
            </button>
          ))}</nav>
          <span className={`connection connection-${connection}`} role="status">
            <i />{connection === "ready" ? (process.env.NEXT_PUBLIC_STATIC_DEMO === "1" ? (
              provider && provider !== "mock" ? `${providerLabels[provider]} · Sẵn sàng` : "Giả lập · Trình duyệt") :
              provider === "mock" ? "Giả lập · Sẵn sàng" : "API sẵn sàng") :
              connection === "pending" ? "Đang kết nối" : "API ngoại tuyến"}
          </span>
        </div>
      </div>
      <main id="main-content" className="workspace" tabIndex={-1}>
        <div hidden={view !== "simulator"}><Simulator showCase={(id) => navigate("risk-ops", id)} /></div>
        {view === "risk-ops" && <RiskOps key={caseId ?? "queue"} initialCase={caseId} openSimulator={() => navigate("simulator")} />}
        {view === "dashboard" && <Dashboard />}
      </main>
    </>
  );
}
