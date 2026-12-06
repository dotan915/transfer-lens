"use client";

import { useEffect, useRef, useState } from "react";
import { BookOpenCheck, Check, Fingerprint, Inbox, ListChecks, RotateCw, ShieldAlert, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Patterns } from "./patterns";
import { api, type ActorRole, type CaseQueue, type CaseRecord, type OpsAction } from "@/lib/api";
import { errorMessage, eventLabels, money, number, riskLabels, signals, statusLabels, time, watchlistLabels } from "@/lib/presentation";

function CaseRow({ record, selected, onSelect }: { record: CaseRecord; selected: boolean; onSelect: () => void }) {
  const level = record.decision.final_risk_level;
  return (
    <button className="queue-row" type="button" aria-pressed={selected} onClick={onSelect}>
      <span className={`case-icon tone-${level.toLowerCase()}`}><ShieldAlert size={17} /></span>
      <span><strong>{record.case_id}</strong><small>{time(new Date(record.created_at))}</small></span>
      <span className="queue-values tabular"><strong>{money(record.transaction.amount_vnd)}</strong><small>{statusLabels[record.status]}</small></span>
    </button>
  );
}

export function RiskOps({ initialCase, openSimulator }: { initialCase: string | null; openSimulator: () => void }) {
  const [status, setStatus] = useState("");
  const [risk, setRisk] = useState("");
  const [selected, setSelected] = useState(initialCase);
  const [queue, setQueue] = useState<CaseQueue | null>(null);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [actor, setActor] = useState<ActorRole>("RISK_ANALYST");
  const [section, setSection] = useState<"queue" | "kb">("queue");
  const heading = useRef<HTMLHeadingElement>(null);
  const active = queue?.cases.find((record) => record.case_id === selected) ?? queue?.cases[0];

  useEffect(() => {
    const controller = new AbortController();
    const load = () => {
      api.cases(status, risk, controller.signal).then((response) => {
        if (controller.signal.aborted) return;
        setQueue(response);
        setError("");
      }, (cause) => {
        if (!controller.signal.aborted) setError(errorMessage(cause));
      });
    };
    load();
    const interval = window.setInterval(load, 5000);
    return () => {
      controller.abort();
      window.clearInterval(interval);
    };
  }, [status, risk, refresh]);

  function resetFeedback() {
    setActionError("");
    setNotice("");
    setNote("");
  }

  function selectCase(caseId: string) {
    resetFeedback();
    setSelected(caseId);
    if (window.matchMedia("(max-width: 759px)").matches) {
      window.requestAnimationFrame(() => heading.current?.focus());
    }
  }

  async function decide(action: OpsAction | "CREATE_DISPUTE_HANDOFF") {
    if (!active || busy) return;
    setBusy(true);
    setActionError("");
    try {
      const updated = action === "CREATE_DISPUTE_HANDOFF" ? await api.handoff(active.case_id, actor)
        : await api.decide(active.case_id, action, note, actor);
      setSelected(updated.case_id);
      setNotice(updated.dispute_handoff_id ? `Mã bàn giao mô phỏng · ${updated.dispute_handoff_id}`
        : `${eventLabels[action]} · ${statusLabels[updated.status]}`);
      setNote("");
      setRefresh((value) => value + 1);
    } catch (cause) {
      setActionError(errorMessage(cause));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="page-head">
        <div><h1>Risk Ops</h1><p>Rà soát bằng chứng, xử lý hồ sơ và cập nhật danh sách theo dõi.</p></div>
        <Button variant="outline" className="refresh-button" onClick={() => setRefresh((value) => value + 1)}><RotateCw /> Làm mới</Button>
      </header>
      <div className="ops-workbar">
        <div className="mode-switch" aria-label="Khu vực Risk Ops">
          <button type="button" aria-pressed={section === "queue"} onClick={() => setSection("queue")}>Hồ sơ</button>
          <button type="button" aria-pressed={section === "kb"} onClick={() => setSection("kb")}>Kho kịch bản</button>
        </div>
        <label className="form-field"><span>Vai trò mô phỏng</span><select value={actor} disabled={busy}
          onChange={event => {resetFeedback();setActor(event.target.value as ActorRole);}}>
          <option value="RISK_ANALYST">Chuyên viên</option>
          <option value="RISK_SUPERVISOR">Giám sát viên</option>
        </select></label>
      </div>
      {section === "kb" ? <Patterns actor={actor} /> : <>
      {error && <p className="standalone-error" role="alert">{error}</p>}
      {notice && <p className="receipt-note ops-notice" role="status"><Check size={16} /> {notice}</p>}
      <div className="ops-grid">
        <section className="content-panel queue-panel">
          <div className="panel-head"><h2>Hàng đợi hồ sơ</h2><span className="count-label tabular">{queue ? `${queue.cases.length} hồ sơ` : "—"}</span></div>
          <div className="filters">
            <label className="form-field"><span>Trạng thái</span>
              <select value={status} onChange={(event) => { resetFeedback(); setStatus(event.target.value); }} disabled={busy}>
                <option value="">Tất cả hồ sơ</option>{Object.entries(statusLabels).filter(([key]) => key !== "LOGGED")
                  .map(([key,label]) => <option key={key} value={key}>{label}</option>)}
              </select>
            </label>
            <label className="form-field"><span>Mức rủi ro</span>
              <select value={risk} onChange={(event) => { resetFeedback(); setRisk(event.target.value); }} disabled={busy}>
                <option value="">Tất cả mức</option><option value="HIGH">Cao</option><option value="MEDIUM">Trung bình</option>
                <option value="LOW">Thấp</option><option value="UNCERTAIN">Chưa đủ dữ kiện</option>
              </select>
            </label>
          </div>
          {queue?.cases.length ? <div className="queue-list">{queue.cases.map((record) => (
            <CaseRow key={record.case_id} record={record} selected={active?.case_id === record.case_id} onSelect={() => selectCase(record.case_id)} />
          ))}</div> : <div className="empty-block"><Inbox size={29} /><h3>{!queue && !error ? "Đang tải hồ sơ…" : "Chưa có hồ sơ phù hợp"}</h3>
            {queue && <p>Giao dịch rủi ro cao và báo cáo từ người dùng sẽ xuất hiện tại đây.</p>}
            {queue && <Button variant="outline" className="refresh-button" onClick={openSimulator}>Mở mô phỏng</Button>}
          </div>}
        </section>

        <section className="content-panel detail-panel" aria-label="Chi tiết hồ sơ">
          {active ? <>
            <div className="panel-head"><div><h2 ref={heading} tabIndex={-1}>{active.case_id}</h2><p>{time(new Date(active.created_at))}</p></div>
              <span className={`state-label tone-${active.decision.final_risk_level.toLowerCase()}`}>{riskLabels[active.decision.final_risk_level]}</span>
            </div>
            <div className="detail-body">
              <dl className="case-metadata">
                <div><dt>Số tiền</dt><dd className="tabular">{money(active.transaction.amount_vnd)}</dd></div>
                <div><dt>Người nhận</dt><dd className="tabular">{active.transaction.recipient_account || "Chưa cung cấp"}</dd></div>
                <div><dt>Điểm Tầng 1</dt><dd className="tabular">{number(active.decision.tier1.tier1_score)}/100</dd></div>
                <div><dt>Trạng thái</dt><dd>{statusLabels[active.status]}</dd></div>
              </dl>
              <section className="detail-section">
                <h3><Fingerprint size={17} /> Tín hiệu Tầng 1</h3>
                {active.decision.tier1.triggered_signals.length ? (
                  <ul className="signal-tags">{active.decision.tier1.triggered_signals.map((signal) => (
                    <li key={signal}>{signals[signal] ?? signal}</li>
                  ))}</ul>
                ) : <p>Không có tín hiệu bổ sung.</p>}
                {!!active.decision.reason_codes?.length && <ul className="signal-tags">{active.decision.reason_codes.map(code =>
                  <li key={code} title={code}>{signals[code] ?? code}</li>)}</ul>}
              </section>
              <section className="detail-section">
                <h3><BookOpenCheck size={17} /> Bằng chứng Tầng 2</h3>
                <p className="ops-summary">{active.decision.tier2?.ops_summary_vi ||
                  (active.decision.fallback_triggered ? "Phân tích tin nhắn tạm gián đoạn. Hồ sơ dùng kết quả kiểm tra ban đầu." : "Hồ sơ được tạo từ kết quả kiểm tra ban đầu.")}</p>
                {active.decision.async_ops_enrichment_status && active.decision.async_ops_enrichment_status !== "DISABLED" &&
                  <p>Tóm tắt hồ sơ · {{QUEUED:"Chờ xử lý",RUNNING:"Đang tạo",COMPLETED:"Đã tạo",FAILED:"Gián đoạn"}[active.decision.async_ops_enrichment_status]}</p>}
                {active.async_ops_summary_vi && <p className="ops-summary">{active.async_ops_summary_vi}</p>}
                {!!active.decision.tier2?.evidence_quotes.length && (
                  <ul className="ops-quotes">{active.decision.tier2.evidence_quotes.map((quote) => <li key={quote}>“{quote}”</li>)}</ul>
                )}
                {active.decision.masked_text && <details className="scenario-settings">
                  <summary>Nội dung đã che thông tin cá nhân</summary><p className="masked-text">{active.decision.masked_text}</p>
                </details>}
              </section>
              <section className="detail-section">
                <h3>Lịch sử người nhận</h3>
                {active.recipient_history.length ? <ul className="compact-history">{active.recipient_history.map((entry) => (
                  <li key={entry.case_id}><strong>{entry.case_id}</strong><span>{riskLabels[entry.risk_level]}</span><time>{time(new Date(entry.created_at))}</time></li>
                ))}</ul> : <p>Chưa có giao dịch trước đó trong phiên mô phỏng.</p>}
              </section>
              {!!(active.audit_log?.length || active.history.length) && <section className="detail-section">
                <h3>Nhật ký hồ sơ</h3>
                <ul className="compact-history">{(active.audit_log?.length ? active.audit_log : active.history).map((entry, index) => (
                  <li key={index}><span><strong>{eventLabels[entry.action] ?? entry.action}</strong>
                    {"actor_role" in entry && <small>{entry.actor_role === "SYSTEM" ? "Hệ thống" : entry.actor_role === "END_USER" ? "Người dùng" :
                      entry.actor_role === "RISK_ANALYST" ? "Chuyên viên" : "Giám sát viên"}</small>}
                    {entry.note && <small>{entry.note}</small>}</span><time>{time(new Date(entry.at))}</time></li>
                ))}</ul>
              </section>}
              {actionError && <p className="form-error" role="alert">{actionError}</p>}
              {actor === "RISK_ANALYST" && ["OPEN","UNDER_REVIEW"].includes(active.status) && <div className="ops-actions">
                <label className="form-field"><span>Ghi chú quyết định</span><textarea value={note} onChange={(event) => setNote(event.target.value)} maxLength={600} rows={2} placeholder="Tùy chọn" /></label>
                <div>
                  {active.status === "OPEN" && <Button variant="outline" onClick={() => decide("START_REVIEW")} disabled={busy}>Bắt đầu rà soát</Button>}
                  {active.transaction.recipient_account && <>
                    <Button className="action primary" onClick={() => decide("ADD_INTERNAL_WATCHLIST")} disabled={busy}><Check /> Thêm vào danh sách theo dõi</Button>
                    <Button variant="outline" onClick={() => decide("PROPOSE_HARD_BLACKLIST")} disabled={busy}>Đề xuất chặn cứng</Button>
                  </>}
                  <Button variant="outline" className="action secondary" onClick={() => decide("MARK_FALSE_POSITIVE")} disabled={busy}><X /> Cảnh báo nhầm</Button>
                </div>
              </div>}
              {active.status === "PENDING_SUPERVISOR_APPROVAL" && <div className="ops-actions">
                <p>Chờ giám sát viên duyệt trước khi áp dụng chặn.</p>
                {actor === "RISK_SUPERVISOR" && <Button className="action primary" onClick={() => decide("APPROVE_HARD_BLACKLIST")} disabled={busy}>Duyệt chặn cứng</Button>}
              </div>}
              {actor === "RISK_SUPERVISOR" && ["CONFIRMED_SCAM","CONFIRMED_SCAM_WATCHLIST","CONFIRMED_HARD_BLACKLIST"].includes(active.status) &&
                <Button variant="outline" onClick={() => decide("CREATE_DISPUTE_HANDOFF")} disabled={busy}>Tạo mã bàn giao tra soát</Button>}
              {active.dispute_handoff_id && <p className="policy-badge">Mã tra soát mô phỏng · {active.dispute_handoff_id}</p>}
            </div>
          </> : <div className="empty-block empty-detail"><BookOpenCheck size={30} /><h2>Chi tiết hồ sơ</h2><p>Chọn một hồ sơ để đọc tín hiệu và bằng chứng.</p></div>}
        </section>
      </div>
      <section className="content-panel watchlist">
        <div className="panel-head"><div className="with-icon"><ListChecks size={19} /><h2>Danh sách theo dõi</h2></div><span className="count-label">{queue ? `${queue.watchlist.length} tài khoản` : "—"}</span></div>
        {queue?.watchlist.length ? <div className="plain-table"><table>
          <thead><tr><th scope="col">Tài khoản</th><th scope="col">Nguồn</th><th scope="col">Hồ sơ</th></tr></thead>
          <tbody>{queue.watchlist.map((entry) => (
            <tr key={entry.recipient_account}><td className="tabular">{entry.recipient_account}</td><td>{watchlistLabels[entry.tier ?? "INTERNAL_WATCHLIST"]}</td><td>{entry.case_id || "—"}</td></tr>
          ))}</tbody>
        </table></div> : <p className="table-empty">Danh sách theo dõi chưa có tài khoản.</p>}
      </section>
      </>}
    </>
  );
}
