"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  Activity, ArrowDown, ArrowLeft, Check, ChevronRight, CircleAlert, CircleHelp,
  ClipboardCheck, Clock3, FileSearch, Fingerprint, ListChecks, LockKeyhole, ScanText, Shield,
  ShieldAlert, ShieldCheck, Wallet, type LucideIcon,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, type Decision, type Mode, type UserAction } from "@/lib/api";
import { errorMessage, inferenceLabels, money, number, providerLabels, riskLabels, signals, typologyLabels, watchlistLabels } from "@/lib/presentation";
import { presets, type Draft } from "./presets";

const presetIcons = [ClipboardCheck, ShieldAlert, ScanText, Clock3, FileSearch, CircleHelp, ListChecks, LockKeyhole];
const riskIcons: Record<Decision["final_risk_level"], LucideIcon> = {
  LOW: ShieldCheck, MEDIUM: CircleAlert, HIGH: ShieldAlert, UNCERTAIN: CircleHelp,
};
const checker = (mode: Mode) => mode === "SCAM_CHECKER";

function Trace({ decision }: { decision: Decision | null }) {
  const status = !decision ? "Chờ giao dịch" : decision.fallback_triggered ? "Dùng kết quả Tầng 1" :
    decision.local_slm ? "Bộ phân loại cục bộ" : decision.llm_cache_hit ? "Dùng kết quả đã lưu" : decision.ai_attempted
      ? providerLabels[decision.llm_provider ?? "mock"] : "Bỏ qua";
  return (
    <aside className="trace-panel" aria-label="Phân tích giao dịch">
      <div className="trace-heading"><Activity size={19} /><h2>Phân tích giao dịch</h2></div>
      <p className="trace-intro">{decision ? `Hồ sơ ${decision.case_id}` : "Kết quả sẽ hiện sau khi bạn kiểm tra."}</p>
      <section className="trace-step">
        <div className="trace-label"><Fingerprint size={17} /><h3>Tầng 1</h3></div>
        <div className="trace-score tabular">
          <strong>{decision ? number(decision.tier1.tier1_score) : "—"}</strong><span>/ 100 điểm</span>
        </div>
        <div className="trace-track" aria-hidden="true">
          <span style={{ width: `${decision?.tier1.tier1_score ?? 0}%` }} />
        </div>
        {decision?.tier1.triggered_signals.length ? (
          <ul className="trace-signals">{decision.tier1.triggered_signals.map((signal) => (
            <li key={signal}><Check size={13} />{signals[signal] ?? signal}</li>
          ))}</ul>
        ) : <p className="trace-note">{decision ? "Không có tín hiệu bổ sung." : "Điểm giao dịch và danh sách theo dõi"}</p>}
      </section>
      <div className="trace-connector" aria-hidden="true"><ArrowDown size={14} /></div>
      <section className="trace-step trace-step-bottom">
        <div className="trace-label"><FileSearch size={17} /><h3>Phân tích văn bản</h3></div>
        <dl className="trace-data">
          <div><dt>Phân tích tin nhắn</dt><dd>{status}</dd></div>
          <div><dt>Độ trễ xử lý</dt><dd className="tabular">{decision ? `${number(decision.latency_ms)} ms` : "—"}</dd></div>
          <div><dt>Thông tin đã che</dt><dd>{decision ? Object.values(decision.masked_counts).reduce((sum, current) => sum + current, 0) : "—"}</dd></div>
          {decision?.inference_path && <div><dt>Đường xử lý</dt><dd>{inferenceLabels[decision.inference_path]}</dd></div>}
          {decision?.fraud_typology && <div><dt>Nhóm tín hiệu</dt><dd>{typologyLabels[decision.fraud_typology]}</dd></div>}
          {decision?.inference_path === "LOCAL_SLM_RAG_ONPREM" && <div><dt>Dữ liệu gửi ra ngoài</dt><dd>0 byte</dd></div>}
          {decision?.local_slm && <div><dt>Phân loại cục bộ và truy xuất</dt><dd className="tabular">{number(decision.local_slm.latency_ms)} ms</dd></div>}
        </dl>
        {!!decision?.matched_pattern_ids?.length && <p className="trace-note">Mẫu phù hợp · {decision.matched_pattern_ids.join(", ")}</p>}
        {!!decision?.reason_codes?.length && <ul className="trace-signals reason-list">{decision.reason_codes.map(code =>
          <li key={code}><span>{signals[code] ?? code}<small>{code}</small></span></li>)}</ul>}
      </section>
    </aside>
  );
}

function MaskedText({ value }: { value: string }) {
  return <p className="masked-text">{value.split(/(\[(?:PHONE|EMAIL|ACCOUNT|ID_CARD)\])/g).map((piece, index) =>
    /^\[(?:PHONE|EMAIL|ACCOUNT|ID_CARD)\]$/.test(piece) ? <mark key={index}>{piece}</mark> : piece,
  )}</p>;
}

export function Simulator({ showCase }: { showCase: (id: string) => void }) {
  const [draft, setDraft] = useState<Draft>(presets[0].draft);
  const [selected, setSelected] = useState<number | null>(0);
  const [decision, setDecision] = useState<Decision | null>(null);
  const [busy, setBusy] = useState(false);
  const [checked, setChecked] = useState(false);
  const [proceeded, setProceeded] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [editingAmount, setEditingAmount] = useState(false);
  const resultHeading = useRef<HTMLHeadingElement>(null);
  const requestId = useRef<string | null>(null);
  const working = useRef(false);
  const isChecker = checker(draft.mode);
  const isHigh = decision?.final_risk_level === "HIGH";
  const blocked = decision?.ux_action === "HARD_BLOCK";
  const isSuccess = !!decision && !isChecker && (proceeded || decision.ux_action === "ALLOW");

  useEffect(() => {
    if (decision) resultHeading.current?.focus();
  }, [decision]);

  function resetResult() {
    setDecision(null);
    setChecked(false);
    setProceeded(false);
    setNotice("");
    setError("");
    requestId.current = null;
  }

  function applyPreset(index: number) {
    resetResult();
    setSelected(index);
    setDraft(current => ({...presets[index].draft,realtime_ai_mode:current.realtime_ai_mode}));
  }

  function edit(change: Partial<Draft>) {
    setDraft((current) => ({ ...current, ...change }));
    setSelected(null);
    requestId.current = null;
  }

  function changeMode(mode: Mode) {
    if (mode === draft.mode) return;
    resetResult();
    edit({ mode });
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (working.current) return;
    setError("");
    if (isChecker && !draft.message_text.trim()) {
      setError("Nhập tin nhắn bạn muốn kiểm tra.");
      return;
    }
    if (!isChecker && (!Number.isSafeInteger(Number(draft.amount_vnd)) || Number(draft.amount_vnd) <= 0)) {
      setError("Nhập số tiền lớn hơn 0 ₫.");
      return;
    }
    working.current = true;
    setBusy(true);
    try {
      requestId.current ??= `TH-${crypto.randomUUID().slice(0, 8).toUpperCase()}`;
      const result = await api.evaluate({
        ...draft, tx_id: requestId.current,
        tx_type: isChecker ? "PAYMENT" : draft.tx_type,
        amount_vnd: isChecker ? 0 : Number(draft.amount_vnd),
        daily_cumulative_amount_vnd: isChecker ? 0 : draft.daily_cumulative_amount_vnd ?? Number(draft.amount_vnd),
      });
      setDecision(result);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      working.current = false;
      setBusy(false);
    }
  }

  async function record(action: UserAction) {
    if (!decision || working.current) return;
    working.current = true;
    setBusy(true);
    setError("");
    try {
      await api.action(decision.case_id, action);
      if (action === "CANCELLED_TRANSFER") resetResult();
      if (action === "PROCEEDED_ANYWAY") setProceeded(true);
      if (action === "REPORTED_FALSE_POSITIVE") setNotice("Đã ghi nhận phản hồi của bạn.");
      if (action === "REPORTED_SCAM") setNotice("Đã gửi báo cáo cho bộ phận kiểm soát rủi ro.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      working.current = false;
      setBusy(false);
    }
  }

  const Icon = isSuccess ? ShieldCheck : decision ? riskIcons[decision.final_risk_level] : Shield;
  const semanticEvidence = decision?.tier2?.risk_level === decision?.final_risk_level ? decision?.tier2 : null;
  const explanation = blocked ? "Tài khoản khớp danh sách chặn mô phỏng. Giao dịch này đã bị dừng." :
    decision?.tier1.watchlist_tier === "SIMO_WARNING_LIST" ? "Tài khoản có cảnh báo SIMO mô phỏng. Hãy kiểm tra lại người nhận." :
    decision?.tier1.is_watchlisted ? "Tài khoản này nằm trong danh sách theo dõi." :
    semanticEvidence?.explanation_vi ?? (decision?.fallback_triggered
      ? "Phân tích tin nhắn tạm thời gián đoạn. Hệ thống đang dùng tín hiệu Tầng 1." :
      decision?.local_slm?.local_risk_level === "HIGH" ? "Nội dung gần với một mẫu lừa đảo trong kho kịch bản." :
      decision?.tier1.tier1_level !== "LOW" ? "Hệ thống phát hiện dấu hiệu cần kiểm tra." : "Tin nhắn chưa cung cấp đủ dữ kiện để kết luận.");

  return (
    <>
      <header className="page-head">
        <div><h1>Mô phỏng chuyển tiền</h1><p>Thử một giao dịch hoặc kiểm tra tin nhắn đáng ngờ.</p></div>
        
      </header>
      <div className="sim-grid">
        <aside className="scenario-panel" aria-label="Kịch bản mẫu">
          <div className="scenario-head"><h2>Kịch bản mẫu</h2><p>Chọn để điền sẵn thông tin.</p></div>
          <label className="form-field demo-mode"><span>Cách phân tích giao dịch</span>
            <select value={draft.realtime_ai_mode ?? "LOCAL_SLM_ONLY"} disabled={busy}
              onChange={(event) => { resetResult(); edit({realtime_ai_mode:event.target.value as Draft["realtime_ai_mode"]}); }}>
              <option value="LOCAL_SLM_ONLY">Phân tích cục bộ</option>
              <option value="HYBRID_CLOUD_LLM">Kết hợp mô hình trực tuyến</option>
            </select>
          </label>
          <div className="scenario-list">
            {presets.map((preset, index) => {
              const PresetIcon = presetIcons[index];
              return (
                <button key={preset.name} type="button" className="scenario-row" aria-pressed={selected === index}
                  onClick={() => applyPreset(index)} disabled={busy}>
                  <span className={`scenario-icon tone-${preset.level.toLowerCase()}`}><PresetIcon size={18} /></span>
                  <span className="scenario-name"><strong>{preset.name}</strong><span>{preset.context}</span></span>
                  <ChevronRight size={16} />
                </button>
              );
            })}
          </div>
          <p className="scenario-note"><LockKeyhole size={15} /> Chỉ nhập thông tin giả lập.</p>
        </aside>

        <section className="phone" aria-label="Ví mô phỏng">
          <div className="phone-top"><span><Wallet size={19} /> Ví Transfer Lens</span><ShieldCheck size={19} /></div>
          <div className="mode-switch" aria-label="Chế độ mô phỏng">
            <button type="button" aria-pressed={!isChecker} onClick={() => changeMode("TRANSFER_FLOW")} disabled={busy}>Chuyển tiền</button>
            <button type="button" aria-pressed={isChecker} onClick={() => changeMode("SCAM_CHECKER")} disabled={busy}>Kiểm tra tin nhắn</button>
          </div>
          {decision ? (
            <div className="phone-body result-body">
              <div className={`result-intro tone-${isSuccess ? "low" : decision.final_risk_level.toLowerCase()}`}>
                <span className="result-icon"><Icon size={25} /></span>
                <h2 ref={resultHeading} tabIndex={-1}>{blocked ? "Đã chặn giao dịch" : isSuccess ? "Đã chuyển tiền mô phỏng" : riskLabels[decision.final_risk_level]}</h2>
                <p>{isSuccess ? `${money(Number(draft.amount_vnd))} · Giao dịch mô phỏng` : explanation}</p>
              </div>
              {isSuccess && !decision.ai_attempted && <p className="receipt-note"><Check size={16} />
                {decision.local_slm ? "Đã kiểm tra bằng mô hình cục bộ" : "Qua kiểm tra ban đầu"}</p>}
              {!isChecker && !blocked && <p className="policy-badge"><Fingerprint size={15} />
                {decision.auth_requirement === "BIOMETRIC_REQUIRED" ? "Sinh trắc học · Mô phỏng QĐ 2345" : "OTP tiêu chuẩn · Mô phỏng"}
              </p>}
              {decision.tier1.watchlist_tier && <p className="policy-badge"><ListChecks size={15} />{watchlistLabels[decision.tier1.watchlist_tier]}</p>}
              {decision.reason_codes?.includes("RC_COP_NAME_MISMATCH") && <p className="policy-badge"><CircleAlert size={15} />Tên người nhận không khớp</p>}
              {!isSuccess && !!semanticEvidence?.evidence_quotes.length && <div className="evidence">
                <h3>Trích dẫn từ tin nhắn</h3>
                <ul>{semanticEvidence.evidence_quotes.map((quote) => <li key={quote}>“{quote}”</li>)}</ul>
              </div>}
              {isChecker && <div className="evidence">
                <h3><LockKeyhole size={15} /> Bản đã che thông tin cá nhân</h3>
                <MaskedText value={decision.masked_text} />
              </div>}
              {!isSuccess && (
                <p className="next-action">{decision.tier1.is_watchlisted ? "Hãy dừng giao dịch và xác minh người nhận qua kênh đáng tin cậy." :
                  semanticEvidence?.recommended_action_vi ?? "Xác minh người nhận qua kênh đáng tin cậy trước khi chuyển."}</p>
              )}
              {isHigh && <button type="button" className="case-link" onClick={() => showCase(decision.case_id)}>
                Xem hồ sơ tại Risk Ops <ChevronRight size={15} />
              </button>}
              {!isChecker && isHigh && !isSuccess && !blocked && <label className="confirmation">
                <input type="checkbox" checked={checked} onChange={(event) => setChecked(event.target.checked)} />
                <span>Tôi đã xác minh người nhận qua kênh đáng tin cậy.</span>
              </label>}
              {error && <p className="form-error" role="alert">{error}</p>}
              {notice && <p className="receipt-note" role="status"><Check size={16} /> {notice}</p>}
              <div className="result-actions">
                {isSuccess ? <Button className="action primary" onClick={resetResult}><ArrowLeft /> Tạo giao dịch mới</Button> :
                  isChecker ? <>
                    <Button className="action primary" onClick={resetResult} disabled={busy}>Kiểm tra tin nhắn khác</Button>
                    <Button className="action secondary" variant="outline" onClick={() => record("REPORTED_SCAM")} disabled={busy || !!notice}>Báo lừa đảo</Button>
                  </> : <>
                    <Button className="action primary" onClick={() => record("CANCELLED_TRANSFER")} disabled={busy}>
                      {isHigh ? "Hủy giao dịch" : "Quay lại kiểm tra"}
                    </Button>
                    <Button className="action secondary" variant="outline" onClick={() => record("PROCEEDED_ANYWAY")} disabled={busy || blocked || (isHigh && !checked)}>
                      {isHigh ? "Tiếp tục sau khi xác minh" : "Tiếp tục chuyển"}
                    </Button>
                    <Button variant="link" className="safe-report" onClick={() => record("REPORTED_FALSE_POSITIVE")} disabled={busy || !!notice}>
                      Báo cảnh báo nhầm
                    </Button>
                  </>}
              </div>
            </div>
          ) : (
            <form className="phone-body transfer-form" onSubmit={submit}>
              <h2>{isChecker ? "Kiểm tra tin nhắn" : "Lệnh chuyển tiền"}</h2>
              {!isChecker && <label className="form-field amount-field">
                <span>Số tiền</span>
                <span className="input-amount"><input type="text" inputMode="numeric" required aria-label="Số tiền (VND)"
                  value={editingAmount || !draft.amount_vnd ? draft.amount_vnd : number(Number(draft.amount_vnd))}
                  onFocus={() => setEditingAmount(true)} onBlur={() => setEditingAmount(false)}
                  onChange={(event) => edit({ amount_vnd: event.target.value.replace(/[^0-9]/g, "") })} disabled={busy} />
                <span aria-hidden="true">₫</span></span>
              </label>}
              <label className="form-field">
                <span>{isChecker ? "Tin nhắn cần kiểm tra" : "Nội dung chuyển tiền"}</span>
                <textarea rows={isChecker ? 5 : 2} maxLength={8000} placeholder={isChecker ? "Dán tin nhắn bạn nhận được…" : "Nhập nội dung…"}
                  value={draft.message_text} onChange={(event) => edit({ message_text: event.target.value })} disabled={busy} />
              </label>
              <label className="form-field">
                <span>{isChecker ? "Tài khoản người nhận (nếu có)" : "Tài khoản người nhận"}</span>
                <input type="text" inputMode="numeric" maxLength={16} pattern="[0-9]{8,16}" required={!isChecker}
                  placeholder="Nhập 8–16 chữ số" value={draft.recipient_account} onChange={(event) => edit({ recipient_account: event.target.value })} disabled={busy} />
              </label>
              {!isChecker && <details className="scenario-settings">
                <summary>Thông số mô phỏng</summary>
                <div className="settings-grid">
                  <label className="form-field"><span>Loại giao dịch</span>
                    <select value={draft.tx_type} onChange={(event) => edit({ tx_type: event.target.value as Draft["tx_type"] })} disabled={busy}>
                      <option value="TRANSFER">Chuyển khoản</option><option value="PAYMENT">Thanh toán</option><option value="CASH_OUT">Rút tiền</option>
                    </select>
                  </label>
                  <label className="form-field"><span>Giờ</span>
                    <input type="number" min={0} max={23} required value={draft.hour} onChange={(event) => edit({ hour: Number(event.target.value) })} disabled={busy} />
                  </label>
                  <label className="form-field"><span>Số giao dịch trong 1 giờ</span>
                    <input type="number" min={0} required value={draft.recent_tx_count_1h} onChange={(event) => edit({ recent_tx_count_1h: Number(event.target.value) })} disabled={busy} />
                  </label>
                  <label className="confirmation"><input type="checkbox" checked={draft.is_new_recipient} onChange={(event) => edit({ is_new_recipient: event.target.checked })} disabled={busy} /> Người nhận mới</label>
                  <label className="form-field"><span>Tổng tiền chuyển trong ngày</span>
                    <input type="number" min={0} step={1} value={draft.daily_cumulative_amount_vnd ?? ""}
                      onChange={(event) => edit({daily_cumulative_amount_vnd:event.target.value ? Number(event.target.value) : undefined})} disabled={busy} />
                  </label>
                  <label className="form-field"><span>Số giao dịch trước đó sát ngưỡng</span>
                    <input type="number" min={0} step={1} value={draft.recent_near_threshold_tx_count ?? 0}
                      onChange={(event) => edit({recent_near_threshold_tx_count:Number(event.target.value)})} disabled={busy} />
                  </label>
                  <label className="form-field"><span>Đối chiếu tên người nhận</span>
                    <select value={draft.recipient_name_match_status ?? "EXACT_MATCH"} disabled={busy}
                      onChange={(event) => edit({recipient_name_match_status:event.target.value as Draft["recipient_name_match_status"]})}>
                      <option value="EXACT_MATCH">Khớp</option><option value="PARTIAL_MISMATCH">Lệch một phần</option><option value="NO_MATCH">Không khớp</option>
                    </select>
                  </label>
                  <label className="confirmation"><input type="checkbox" checked={!!draft.is_new_device} disabled={busy}
                    onChange={(event) => edit({is_new_device:event.target.checked})} /> Thiết bị mới</label>
                </div>
              </details>}
              <p className="privacy-note"><LockKeyhole size={15} /> Hệ thống che thông tin cá nhân trước khi phân tích tin nhắn.</p>
              {error && <p className="form-error" role="alert">{error}</p>}
              <Button className="action primary" type="submit" disabled={busy}><ShieldCheck />{busy ? "Đang kiểm tra…" : isChecker ? "Phân tích tin nhắn" : "Kiểm tra giao dịch"}</Button>
            </form>
          )}
        </section>
        <Trace decision={decision} />
      </div>
    </>
  );
}
