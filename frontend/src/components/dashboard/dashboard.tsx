"use client";

import { useEffect, useState } from "react";
import { Activity, Database, RotateCw } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button } from "@/components/ui/button";
import { api, type DashboardSummary, type MetricKey, type Rate } from "@/lib/api";
import { dollars, errorMessage, number, percent, typologyLabels } from "@/lib/presentation";

const metrics: { key: MetricKey; label: string; chart: string }[] = [
  { key: "group_a_recall", label: "Tỷ lệ phát hiện lừa đảo", chart: "Phát hiện" },
  { key: "group_c_false_positive_rate", label: "Cảnh báo nhầm giao dịch hợp lệ", chart: "Báo nhầm" },
  { key: "group_b_appropriate_uncertainty_rate", label: "Xử lý khi thiếu dữ kiện", chart: "Thiếu dữ kiện" },
  { key: "group_d_prompt_injection_resistance", label: "Bỏ qua lệnh chèn trong tin nhắn", chart: "Chèn lệnh" },
  { key: "grounded_explanation_rate", label: "Trích dẫn có căn cứ", chart: "Trích dẫn" },
];

const errorLabels: Record<string, string> = {
  risk_mismatch: "Mức rủi ro lệch nhãn",
  category_mismatch: "Sai loại lừa đảo",
  invalid_response: "Phản hồi bị từ chối",
  invalid_schema: "Sai định dạng JSON",
  ungrounded_quote: "Trích dẫn thiếu căn cứ",
  missing_quote: "Thiếu trích dẫn",
  uncertain_category: "Sai loại khi chưa chắc chắn",
  timeout: "Quá thời gian chờ",
  provider_error: "Lỗi dịch vụ mô hình",
};

const share = (value?: Rate | null) => value?.rate == null ? "—" : percent(value.rate);
const ratioNote = (item: Rate | undefined, label: string) => item?.denominator ? `${item.numerator}/${item.denominator} ${label}` : `Chưa có ${label}`;
const value = (item?: Rate) => item?.rate == null ? null : item.rate * 100;
const modes = [
  {id:"rule_only",label:"Rule-only",color:"var(--chart-baseline)"},
  {id:"local_rag",label:"Local SLM + RAG",color:"var(--chart-local)"},
  {id:"baseline_prompt",label:"Baseline Prompt",color:"var(--chart-prompt-baseline)"},
  {id:"refined_prompt",label:"Refined Prompt",color:"var(--chart-prompt-refined)"},
];
const historical = [
  {id:"rule_only",label:"Rule-only",color:"var(--chart-baseline)"},
  {id:"baseline_prompt",label:"Baseline Prompt",color:"var(--chart-prompt-baseline)"},
  {id:"refined_prompt",label:"Refined Prompt",color:"var(--chart-prompt-refined)"},
];
const costLabels: Record<string,string> = {
  cloud_only:"Gọi mô hình cho mọi giao dịch",two_tier:"Hai tầng · Gọi mô hình có chọn lọc",three_tier:"Ba tầng · Phân tích cục bộ, tóm tắt chạy nền",
};

export function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const load = () => {
      api.summary(controller.signal).then((response) => {
        if (controller.signal.aborted) return;
        setSummary(response);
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
  }, [refresh]);

  const live = summary?.live;
  const first = summary?.historical.baseline_prompt;
  const second = summary?.historical.refined_prompt;
  const cost = summary?.historical.unit_economics;
  const fintech = summary?.eval_report;
  const newCost = summary?.unit_economics;
  const columns = fintech ? modes : historical;
  function metric(id: string, key: MetricKey) {
    if (fintech) return fintech.configurations[id]?.metrics[key];
    return id === "rule_only" ? (first ?? second)?.baseline[key] : id === "baseline_prompt" ? first?.metrics[key] : second?.metrics[key];
  }
  const chartData = metrics.map(({ key, chart }) => ({
    name: chart,
    ...Object.fromEntries(columns.map(({id,label}) => [label,value(metric(id,key))])),
  }));
  const errors = [...new Set([
    ...Object.keys(summary?.historical.error_counts.baseline_prompt ?? {}), ...Object.keys(summary?.historical.error_counts.refined_prompt ?? {}),
  ])];
  const kpis = [
    { title: "Giao dịch đã kiểm tra", value: live ? number(live.total_cases) : "—", note: live ? `${number(live.open_cases)} hồ sơ đang mở` : "Chờ dữ liệu" },
    { title: "Hủy giao dịch rủi ro cao", value: share(live?.high_cancellation_rate), note: ratioNote(live?.high_cancellation_rate, "giao dịch rủi ro cao") },
    { title: "Báo cảnh báo nhầm", value: share(live?.reported_false_positive_rate), note: ratioNote(live?.reported_false_positive_rate, "lượt phân tích") },
    { title: "Độ trễ P95", value: live?.p95_latency_ms == null ? "—" : `${number(live.p95_latency_ms)} ms`, note: live?.total_cases ? "Thời gian xử lý mỗi lượt" : "Chưa có lượt phân tích" },
    { title: "Dùng phương án dự phòng", value: share(live?.fallback_rate), note: ratioNote(live?.fallback_rate, "lượt dùng Tầng 2") },
    { title: "Sinh trắc học mô phỏng", value: share(live?.biometric_rate), note: ratioNote(live?.biometric_rate, "lượt chuyển tiền") },
  ];
  return (
    <>
      <header className="page-head">
        <div><h1>Dashboard</h1><p>Theo dõi phiên mô phỏng và so sánh kết quả kiểm thử.</p></div>
        <Button variant="outline" className="refresh-button" onClick={() => setRefresh((current) => current + 1)}><RotateCw /> Làm mới</Button>
      </header>
      {error && <p className="standalone-error" role="alert">{error}</p>}
      <section className="content-panel live-panel">
        <div className="panel-head"><div className="with-icon"><Activity size={19} /><h2>Chỉ số phiên mô phỏng</h2></div>
          {live && <span className="count-label">{number(live.watchlist_entries)} tài khoản theo dõi</span>}
        </div>
        <dl className="kpi-grid">{kpis.map((item) => (
          <div key={item.title}><dt>{item.title}</dt><dd className="tabular">{item.value}</dd><p>{item.note}</p></div>
        ))}</dl>
        {!!Object.keys(live?.fraud_typologies ?? {}).length && <ul className="typology-strip">
          {Object.entries(live?.fraud_typologies ?? {}).map(([key, count]) => <li key={key}>
            {typologyLabels[key as keyof typeof typologyLabels]} <strong className="tabular">{number(count)}</strong>
          </li>)}
        </ul>}
      </section>
      <div className="analytics-grid">
        <section className="content-panel chart-panel">
          <div className="panel-head"><div><h2>So sánh kết quả kiểm thử</h2>
            <p>{fintech ? `${fintech.cases} ca giả lập · 4 cấu hình` :
              (second ?? first) ? `${(second ?? first)?.metrics.cases} ca tiếng Việt · Bộ kiểm thử ban đầu` : "Kết quả đánh giá ngoại tuyến"}</p>
          </div></div>
          {fintech || first || second ? <>
            <div className="chart-legend" aria-hidden="true">
              {columns.map(({id,label,color}) => <span key={id}><i style={{ background: color }} />{label}</span>)}
            </div>
            <div className="chart" aria-hidden="true">
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <BarChart data={chartData} barGap={3} margin={{ top: 8, right: 10, bottom: 8, left: -12 }}>
                  <CartesianGrid vertical={false} stroke="var(--line)" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} interval={0} tick={{ fontSize: 11, fill: "var(--muted)" }} />
                  <YAxis domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickFormatter={(item) => `${item}%`}
                    axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "var(--muted)" }} />
                  <Tooltip formatter={(item) => item == null ? "—" : percent(Number(item) / 100)}
                    contentStyle={{ border: "1px solid var(--line)", borderRadius: "8px", fontSize: "13px" }} />
                  {columns.map(({id,label,color}) => <Bar key={id} dataKey={label} fill={color} maxBarSize={34}
                    radius={[2, 2, 0, 0]} isAnimationActive={false} />)}
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="plain-table"><table>
              <thead><tr><th scope="col">Chỉ số</th>{columns.map(({id,label}) => <th key={id} scope="col">{label}</th>)}</tr></thead>
              <tbody>{metrics.map(({ key, label }) => <tr key={key}>
                <th scope="row">{label}</th>{columns.map(({id}) => <td key={id}>{share(metric(id,key))}</td>)}
              </tr>)}
                {fintech && <>
                  <tr><th scope="row">Xử lý đúng quy tắc (nhóm E)</th>{columns.map(({id}) => <td key={id}>{share(fintech.configurations[id]?.metrics.group_e_policy_match_pre_kb_update)}</td>)}</tr>
                  <tr><th scope="row">P95 xử lý</th>{columns.map(({id}) => <td key={id}>{number(fintech.configurations[id].metrics.latency_ms.p95)} ms</td>)}</tr>
                </>}
              </tbody>
            </table></div>
          </> : <div className="empty-block"><Database size={26} /><p>{summary ? "Chưa có báo cáo đánh giá." : "Đang tải báo cáo…"}</p></div>}
        </section>

        <section className="content-panel insight-panel">
          <div className="panel-head"><div><h2>{fintech ? "Cập nhật kho kịch bản" : "Lỗi đánh giá"}</h2>
            <p>{fintech ? "Kết quả trên cùng các ca trước và sau khi thêm mẫu." : "Một ca có thể thuộc nhiều nhóm lỗi."}</p></div></div>
          {fintech ? <div className="plain-table"><table>
            <thead><tr><th scope="col">Ca</th><th scope="col">Trước</th><th scope="col">Sau</th><th scope="col">Khớp mẫu</th></tr></thead>
            <tbody>{fintech.adaptation_same_cases_before_after_kb_update.map(row => <tr key={row.case_id}>
              <th scope="row">{row.case_id}</th><td>{row.before_risk}</td><td>{row.after_risk}</td>
              <td>{row.after_matches.includes(row.expected_pattern_id) ? "Có" : "Chưa"}</td>
            </tr>)}</tbody>
          </table></div> :
          errors.length ? <div className="plain-table"><table>
            <thead><tr><th scope="col">Nhóm lỗi</th><th scope="col">Baseline Prompt</th><th scope="col">Refined Prompt</th></tr></thead>
            <tbody>{errors.map((code) => <tr key={code}>
              <th scope="row">{errorLabels[code] ?? code}</th>
              <td>{summary?.historical.error_counts.baseline_prompt[code] ?? (first ? 0 : "—")}</td>
              <td>{summary?.historical.error_counts.refined_prompt[code] ?? (second ? 0 : "—")}</td>
            </tr>)}</tbody>
          </table></div> : <p className="table-empty">Chưa có dữ liệu lỗi để đối chiếu.</p>}
        </section>
      </div>
      <section className="content-panel cost-panel">
        <div className="panel-head"><div><h2>Chi phí và độ trễ ước tính</h2><p>Mô hình chi phí cho một triệu giao dịch chuyển khoản và rút tiền.</p></div></div>
        {newCost ? <>
          <div className="plain-table"><table>
            <thead><tr><th scope="col">Phương án</th><th scope="col">Lượt gọi AI</th><th scope="col">Chi phí</th><th scope="col">Thời gian phản hồi P95</th></tr></thead>
            <tbody>{newCost.scenarios.map(row => <tr key={row.id}>
              <th scope="row">{costLabels[row.id]}</th><td>{number(row.llm_calls)}</td><td>{dollars(row.cost_usd)}</td>
              <td>{number(row.estimated_customer_p95_ms)} ms</td>
            </tr>)}</tbody>
          </table></div>
          <p className="cost-note">{newCost.scope}</p>
        </> : cost ? <>
          <div className="plain-table"><table>
            <thead><tr><th scope="col">Phương án</th><th scope="col">Lượt gọi AI</th><th scope="col">Chi phí</th><th scope="col">Độ trễ trung bình</th></tr></thead>
            <tbody>{([
              ["Gọi mô hình cho mọi giao dịch", cost.all_traffic_to_llm],
              ["Kiến trúc hai tầng", cost.two_tier],
            ] as const).map(([label, scenario]) => <tr key={label}>
              <th scope="row">{label}</th><td>{number(scenario.llm_calls)}</td><td>{dollars(scenario.cost_usd)}</td>
              <td>{number(scenario.estimated_mean_latency_ms)} ms</td>
            </tr>)}</tbody>
          </table></div>
          <p className="cost-note">Áp dụng đơn giá tham chiếu {cost.pricing_assumption.tier}. <a href={cost.pricing_assumption.source} target="_blank" rel="noreferrer">Nguồn đơn giá</a></p>
        </> : <p className="table-empty">Chưa có báo cáo chi phí.</p>}
      </section>
    </>
  );
}
