import {
  existsSync,
  readFileSync,
  readdirSync,
} from "node:fs";
import { join, relative } from "node:path";

const ROOT = join(
  process.env.HOME || "",
  ".llm-wiki/wiki"
);

const MAX_CHARS = 4500;
const MAX_DOCS = 5;
const RADIUS = 3;

type Doc = {
  path: string;
  lines: string[];
  title: string;
  id: string;
  kind: string;
  score: number;
  hits: number[];
};

function walk(dir: string): string[] {
  if (!existsSync(dir)) return [];

  const out: string[] = [];

  for (const entry of readdirSync(dir, {
    withFileTypes: true,
  })) {
    const full = join(dir, entry.name);

    if (entry.isDirectory()) {
      out.push(...walk(full));
    } else if (
      entry.isFile() &&
      entry.name.endsWith(".md")
    ) {
      out.push(full);
    }
  }

  return out;
}

function tokens(text: string): string[] {
  const lower = text.toLowerCase();

  const latin = lower.match(
    /[a-z][a-z0-9-]*/g
  ) || [];

  const han = lower.match(
    /[\u3400-\u9fff]{2,}/g
  ) || [];

  const hanGrams: string[] = [];

  for (const phrase of han) {
    for (let i = 0; i < phrase.length - 1; i++) {
      hanGrams.push(phrase.slice(i, i + 2));
    }
  }

  const stop = new Set([
    "combat", "cinderella", "wiki",
    "根據", "正史", "回答", "簡短",
    "來源", "行號", "路徑", "什麼",
    "屬於", "當時", "是否", "請附",
  ]);

  return [...new Set([...latin, ...hanGrams])]
    .filter(x => x.length >= 2 && !stop.has(x));
}

function loadDocs(): Doc[] {
  const docs: Doc[] = [];

  for (const file of walk(ROOT)) {
    try {
      const lines = readFileSync(
        file, "utf8"
      ).split(/\r?\n/);

      const path = relative(ROOT, file);
      const header = lines.slice(0, 40).join("\n");

      const title =
        header.match(/^title:\s*(.+)$/m)?.[1] ||
        lines.find(x => x.startsWith("# ")) ||
        path;

      const id =
        path.match(/CC-CHR-\d+[A-Z]?/i)?.[0] ||
        path.match(/CC-EQ-\d+/i)?.[0] ||
        header.match(/(?:character_id|equipment_id):\s*([^\n]+)/i)?.[1] ||
        "";

      const kind =
        path.includes("characters/") ||
        path === "entities/hestia.md"
          ? "character"
          : path.includes("equipment/")
          ? "equipment"
          : path.includes("stories/")
          ? "story"
          : "other";

      docs.push({
        path,
        lines,
        title,
        id: id.toUpperCase(),
        kind,
        score: 0,
        hits: [],
      });
    } catch {
      // Ignore unreadable files.
    }
  }

  return docs;
}

function rank(
  doc: Doc,
  query: string,
  terms: string[]
): Doc {
  const path = doc.path.toLowerCase();
  const title = doc.title.toLowerCase();
  const lowerQuery = query.toLowerCase();

  let score = 0;
  const scoredHits: Array<[number, number]> = [];

  for (const term of terms) {
    if (path.includes(term)) score += 100;
    if (title.includes(term)) score += 80;

    let count = 0;

    for (let i = 0; i < doc.lines.length; i++) {
      const line = doc.lines[i].toLowerCase();

      if (!line.includes(term)) continue;

      let value = 5;

      if (line.startsWith("#")) value += 12;
      if (i < 12) value += 5;

      scoredHits.push([i, value]);
      count++;
    }

    score += Math.min(count, 8) * 2;
  }

  if (
    doc.id &&
    lowerQuery.includes(doc.id.toLowerCase())
  ) {
    score += 250;
  }

  if (
    doc.kind === "character" &&
    terms.some(t => path.includes(t))
  ) {
    score += 80;
  }

  if (
    doc.kind === "equipment" &&
    terms.some(t => path.includes(t))
  ) {
    score += 60;
  }

  const lineScores = new Map<number, number>();

  for (const [i, value] of scoredHits) {
    lineScores.set(
      i,
      (lineScores.get(i) || 0) + value
    );
  }

  const hits = [...lineScores.entries()]
    .sort((a, b) => b[1] - a[1] || a[0] - b[0])
    .map(([i]) => i);

  return { ...doc, score, hits };
}

function resolveEntities(
  docs: Doc[],
  initial: Doc[],
  query: string
): Doc[] {
  const selected = new Map<string, Doc>();

  for (const doc of initial) {
    selected.set(doc.path, doc);
  }

  const ids = new Set<string>();

  for (const doc of initial.slice(0, 4)) {
    const text = doc.lines
      .filter(line =>
        /CC-CHR-\d+|CC-EQ-\d+/i.test(line)
      )
      .slice(0, 30)
      .join("\n");

    for (const match of text.matchAll(
      /CC-CHR-\d+[A-Z]?/gi
    )) {
      ids.add(match[0].toUpperCase());
    }
  }

  for (const match of query.matchAll(
    /CC-CHR-\d+[A-Z]?/gi
  )) {
    ids.add(match[0].toUpperCase());
  }

  const candidates = docs
    .filter(doc =>
      doc.kind === "character" &&
      ids.has(doc.id)
    )
    .sort((a, b) => b.score - a.score);

  for (const doc of candidates) {
    if (selected.size >= MAX_DOCS) break;

    selected.set(doc.path, doc);
  }

  return [...selected.values()];
}

function snippet(doc: Doc): string {
  const chosen = new Set<number>();

  const hits = doc.hits.slice(0, 4);

  for (const hit of hits) {
    const start = Math.max(0, hit - RADIUS);
    const end = Math.min(
      doc.lines.length,
      hit + RADIUS + 1
    );

    for (let i = start; i < end; i++) {
      chosen.add(i);
    }
  }

  const lines = [...chosen]
    .sort((a, b) => a - b)
    .map(i => `${i + 1}: ${doc.lines[i]}`);

  return [
    `SOURCE: ${doc.path}`,
    ...lines,
  ].join("\n");
}

function retrieve(query: string): string {
  const docs = loadDocs();
  const terms = tokens(query);

  if (!terms.length) return "";

  const ranked = docs
    .map(doc => rank(doc, query, terms))
    .filter(doc => doc.score > 0)
    .sort((a, b) =>
      b.score - a.score ||
      a.path.localeCompare(b.path)
    );

  const initial = ranked.slice(0, 3);
  const expanded = resolveEntities(
    ranked,
    initial,
    query
  );

  const selected = expanded
    .sort((a, b) =>
      b.score - a.score ||
      a.path.localeCompare(b.path)
    )
    .slice(0, MAX_DOCS);

  let evidence = "";

  for (const doc of selected) {
    const part = snippet(doc);

    if (
      evidence.length + part.length >
      MAX_CHARS
    ) continue;

    evidence += (
      evidence ? "\n\n---\n\n" : ""
    ) + part;
  }

  return evidence;
}

export default function canonGuard(pi: any) {
  pi.on(
    "before_agent_start",
    async (event: any) => {
      if (event.messageType !== "user") return;

      const prompt = event.prompt || "";

      if (!/Combat Cinderella|S0?[1-4]E\d+|Season\s*[1-4]|正史|劇情|角色|柯家|Carrie|Natalica|Sapphire Fox|Aether Gear|HESTIA|ORSIRIS|Francisco|Hestia Core/i.test(prompt)) {
        return;
      }

      const evidence = retrieve(prompt);
      if (!evidence) return;

      return {
        message: {
          customType: "canon-guard",
          display: false,
          content: [{
            type: "text",
            text: [
              "COMBAT CINDERELLA CANON EVIDENCE",
              "Use only claims supported by the cited lines.",
              "Never invent source paths or line numbers.",
              "Preserve chronology and character identity.",
              "If evidence is insufficient, use wiki tools.",
              "",
              evidence,
            ].join("\n"),
          }],
        },
      };
    }
  );
}
