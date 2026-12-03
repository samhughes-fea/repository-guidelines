// Generated regions. A generated file marks the part the generator owns with a
// begin and an end line containing `>>> devloop:generated` and
// `<<< devloop:generated`. The generator rewrites only what is between them;
// everything else in the file belongs to the consumer.

const BEGIN = ">>> devloop:generated";
const END = "<<< devloop:generated";

/** The generated regions of a text: [{start, end}] line indices, markers included. */
export function regions(text) {
  const lines = text.split("\n");
  const out = [];
  let open = null;
  lines.forEach((l, i) => {
    if (l.includes(BEGIN)) {
      if (open !== null) throw new Error(`line ${i + 1}: generated region opened twice`);
      open = i;
    } else if (l.includes(END)) {
      if (open === null) throw new Error(`line ${i + 1}: generated region closed but never opened`);
      out.push({ start: open, end: i });
      open = null;
    }
  });
  if (open !== null) throw new Error(`line ${open + 1}: generated region never closed`);
  return out;
}

/**
 * What applying a rendered template file to an existing one does.
 *   create     the file does not exist
 *   unchanged  nothing to do
 *   update     the generated regions differ; content is the merge
 *   conflict   the file exists and cannot be merged safely (no or mismatched regions)
 */
export function plan(existing, rendered) {
  if (existing === null) return { action: "create", content: rendered };
  if (existing === rendered) return { action: "unchanged", content: existing };
  let theirs;
  let ours;
  try {
    theirs = regions(existing);
    ours = regions(rendered);
  } catch (e) {
    return { action: "conflict", reason: e.message };
  }
  if (!ours.length) return { action: "conflict", reason: "the file differs and the template has no generated region to update" };
  if (theirs.length !== ours.length) return { action: "conflict", reason: `the file has ${theirs.length} generated region(s), the template ${ours.length}` };
  const have = existing.split("\n");
  const want = rendered.split("\n");
  // Rebuild from the existing file, replacing each region with the template's.
  const out = [];
  let at = 0;
  theirs.forEach((r, i) => {
    out.push(...have.slice(at, r.start), ...want.slice(ours[i].start, ours[i].end + 1));
    at = r.end + 1;
  });
  out.push(...have.slice(at));
  const content = out.join("\n");
  return content === existing ? { action: "unchanged", content } : { action: "update", content };
}
