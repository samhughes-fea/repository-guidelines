// assert-disposition (rule 6: agents propose, mechanisms adjudicate).
//
// A finding's triage is valid when:
// - it has a disposition (untriaged findings fail the assertion);
// - an accepted finding a judge proposed carries at least one piece of
//   mechanism evidence beside the judge's own words: authoritative graph
//   evidence, a mutation result, a measurement, or a reference to an event or
//   artifact a mechanism produced;
// - a resolved finding names a non-agent resolver (the schema's resolved_by
//   pattern already refuses judge:, this repeats it for documents validated
//   against an older schema).

const MECHANISM_BLOCKS = ["mutation_evidence", "measurement", "event_ref", "artifact_ref"];

export function assertDisposition(finding) {
  const errors = [];
  if (!finding || typeof finding !== "object") return ["finding must be an object"];
  const id = finding.finding_id ?? "<no id>";
  if (!finding.disposition) errors.push(`${id}: no disposition (untriaged)`);

  const byJudge = typeof finding.detected_by === "string" && finding.detected_by.startsWith("judge:");
  if (byJudge && finding.disposition === "accepted") {
    const ev = finding.evidence ?? {};
    const mechanism = MECHANISM_BLOCKS.some((k) => k in ev) || ev.graph_evidence?.authoritative === true;
    if (!mechanism) {
      errors.push(`${id}: accepted on a judge's assertion alone; add authoritative graph_evidence, mutation_evidence, measurement, event_ref or artifact_ref`);
    }
  }
  if (finding.status === "resolved") {
    const by = finding.resolved_by ?? "";
    if (!by) errors.push(`${id}: resolved without resolved_by`);
    else if (/^(judge|agent|llm):/.test(by)) errors.push(`${id}: resolved_by ${by} is an agent; a mechanism or a human must confirm a resolution`);
    if (finding.disposition !== "accepted") errors.push(`${id}: resolved but disposition is ${finding.disposition ?? "missing"}`);
  }
  return errors;
}
