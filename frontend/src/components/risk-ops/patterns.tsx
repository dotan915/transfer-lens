"use client";

import {useEffect, useState, type FormEvent} from "react";
import {BookOpenCheck, Plus} from "lucide-react";
import {Button} from "@/components/ui/button";
import {api, type ActorRole, type ScamPattern} from "@/lib/api";
import {errorMessage} from "@/lib/presentation";

const blank: ScamPattern = {pattern_id:"",title:"",description_vi:"",key_phrases:[],
  scam_category:"OTHER_SUSPICIOUS",risk_level:"HIGH",status:"ACTIVE"};

export function Patterns({actor}: {actor: ActorRole}) {
  const [rows,setRows] = useState<ScamPattern[]>([]);
  const [draft,setDraft] = useState<ScamPattern>(blank);
  const [terms,setTerms] = useState("");
  const [message,setMessage] = useState("");
  const [notice,setNotice] = useState("");
  const [busy,setBusy] = useState(false);
  const editable = actor === "RISK_ANALYST";
  useEffect(() => {
    let alive = true;
    api.patterns().then((items) => { if (alive) setRows(items); }, (cause) => { if (alive) setMessage(errorMessage(cause)); });
    return () => {alive = false;};
  },[]);
  function select(pattern: ScamPattern) {
    setDraft(pattern);
    setTerms(pattern.key_phrases.join("\n"));
    setMessage("");
    setNotice("");
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editable || busy) return;
    setBusy(true);
    setMessage("");
    setNotice("");
    try {
      const saved = await api.savePattern({...draft,key_phrases:terms.split("\n").map(word => word.trim()).filter(Boolean)},actor);
      setRows(current => [...current.filter(item => item.pattern_id !== saved.pattern_id),saved]);
      setDraft(saved);
      setNotice("Đã cập nhật kho mẫu. Lần kiểm tra tiếp theo sẽ dùng mẫu đang hoạt động.");
    } catch (cause) {
      setMessage(errorMessage(cause));
    } finally {setBusy(false);}
  }
  return <section className="content-panel">
    <div className="panel-head"><div className="with-icon"><BookOpenCheck size={18}/><h2>Kho kịch bản lừa đảo</h2></div>
      {editable && <Button variant="outline" onClick={() => select(blank)}><Plus/>Tạo mẫu</Button>}
    </div>
    <div className="kb-grid">
      <div className="kb-list">{rows.map(row => <button key={row.pattern_id} type="button"
        aria-pressed={draft.pattern_id === row.pattern_id} onClick={() => select(row)}>
        <strong>{row.title}</strong><small>{row.pattern_id} · {row.status === "ACTIVE" ? "Đang dùng" : "Đã tắt"}</small>
      </button>)}</div>
      <form className="kb-form" onSubmit={submit}>
        <h3>{draft.title || "Mẫu kịch bản mới"}</h3>
        <p>Mẫu dùng cho dữ liệu giả lập. Nhập mỗi cụm từ trên một dòng.</p>
        <fieldset disabled={!editable || busy}>
          <label className="form-field">Mã mẫu<input required maxLength={80} pattern="[A-Za-z0-9_.\-]+" value={draft.pattern_id}
            onChange={event => setDraft({...draft,pattern_id:event.target.value})}/></label>
          <label className="form-field">Tiêu đề<input required maxLength={100} value={draft.title}
            onChange={event => setDraft({...draft,title:event.target.value})}/></label>
          <label className="form-field">Cụm từ nhận diện<textarea required rows={3} maxLength={1500} value={terms} onChange={event => setTerms(event.target.value)}/></label>
          <label className="form-field">Mô tả<textarea required rows={2} maxLength={360} value={draft.description_vi}
            onChange={event => setDraft({...draft,description_vi:event.target.value})}/></label>
          <div className="settings-grid">
            <label className="form-field">Mức tín hiệu<select value={draft.risk_level}
              onChange={event => setDraft({...draft,risk_level:event.target.value as ScamPattern["risk_level"]})}>
              <option value="HIGH">Cao</option><option value="MEDIUM">Trung bình</option>
            </select></label>
            <label className="form-field">Trạng thái<select value={draft.status}
              onChange={event => setDraft({...draft,status:event.target.value as ScamPattern["status"]})}>
              <option value="ACTIVE">Đang dùng</option><option value="INACTIVE">Đã tắt</option>
            </select></label>
          </div>
          {editable && <Button className="action primary" type="submit">{busy ? "Đang lưu…" : "Lưu mẫu kịch bản"}</Button>}
        </fieldset>
        {message && <p className="form-error" role="alert">{message}</p>}
        {notice && <p className="receipt-note" role="status">{notice}</p>}
      </form>
    </div>
  </section>;
}
