#!/usr/bin/env python3
"""
Session 1: Computational Linguistics Pre-Analysis
Reads all 573 transcripts once, outputs 8 analysis artifacts.
Zero LLM calls — pure statistical NLP.
"""

import json
import re
import os
from collections import Counter, defaultdict
from pathlib import Path
from itertools import islice

# ── Config ──────────────────────────────────────────────
SRC = Path("./transcripts")  # 语料目录: 视频转录 .md 文件
OUT = Path("C:/Users/Administrator/.claude/skills/erduo-style/data")
OUT.mkdir(parents=True, exist_ok=True)

# ── Helpers ─────────────────────────────────────────────
def slug(path):
 return path.stem # e.g. "0001_sL5hPovH1vU"

def paragraphs(text):
 """Split text into non-empty paragraphs (blank-line separated)."""
 return [p.strip() for p in text.split('\n\n') if p.strip()]

def sentences(text):
 """Naive sentence split for English transcripts."""
 return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 10]

def window(text, n):
 """Sliding window of N sentences from text start."""
 sents = sentences(text)
 return ' '.join(sents[:n])

# ── Load all files ──────────────────────────────────────
print(f"Loading transcripts from {SRC}...")
files = sorted(SRC.glob("*.md"))
print(f"Found {len(files)} files")

corpus = {}
for f in files:
 try:
  text = f.read_text(encoding='utf-8')
  if len(text) > 200:
   corpus[slug(f)] = text
 except Exception as e:
  print(f" WARN: {f.name} — {e}")

print(f"Loaded {len(corpus)} valid transcripts")

# ═══════════════════════════════════════════════════════════
# 1. STRUCTURAL FINGERPRINT
# ═══════════════════════════════════════════════════════════
print("\n[1/8] Structural fingerprint...")

struct_stats = {}
for name, text in corpus.items():
 paras = paragraphs(text)
 para_lens = [len(p.split()) for p in paras]
 sents = sentences(text)
 sent_lens = [len(s.split()) for s in sents]

 struct_stats[name] = {
  "total_chars": len(text),
  "total_words": len(text.split()),
  "num_paragraphs": len(paras),
  "avg_para_words": round(sum(para_lens)/max(len(para_lens),1), 1),
  "para_len_spread": round(max(para_lens) - min(para_lens), 1) if para_lens else 0,
  "num_sentences": len(sents),
  "avg_sent_words": round(sum(sent_lens)/max(len(sent_lens),1), 1),
  "sent_len_spread": round(max(sent_lens) - min(sent_lens), 1) if sent_lens else 0,
 }

# Cluster by length
sizes = [(n, s["total_chars"]) for n, s in struct_stats.items()]
sizes.sort(key=lambda x: -x[1])

# Categorize
short = [n for n, c in sizes if c < 8000]
medium = [n for n, c in sizes if 8000 <= c < 25000]
long = [n for n, c in sizes if 25000 <= c < 50000]
epic = [n for n, c in sizes if c >= 50000]

# Cluster by avg paragraph length (delivery style)
para_avg = [(n, s["avg_para_words"]) for n, s in struct_stats.items()]
staccato = [n for n, a in para_avg if a < 30]  # short bursts
balanced = [n for n, a in para_avg if 30 <= a < 60]
narrative = [n for n, a in para_avg if a >= 60] # long-form story

overview = {
 "total_files": len(corpus),
 "total_words": sum(s["total_words"] for s in struct_stats.values()),
 "total_chars": sum(s["total_chars"] for s in struct_stats.values()),
 "size_distribution": {
  "short (<8KB)": len(short),
  "medium (8-25KB)": len(medium),
  "long (25-50KB)": len(long),
  "epic (50KB+)": len(epic),
 },
 "delivery_style": {
  "staccato (<30w/para)": len(staccato),
  "balanced (30-60w/para)": len(balanced),
  "narrative (60+w/para)": len(narrative),
 },
 "avg_words_per_file": round(sum(s["total_words"] for s in struct_stats.values()) / len(corpus)),
 "avg_sent_words": round(sum(s["avg_sent_words"] for s in struct_stats.values()) / len(corpus), 1),
}

with open(OUT / "corpus_stats.json", "w", encoding="utf-8") as f:
 json.dump(overview, f, indent=2, ensure_ascii=False)
# Don't save full struct_stats — too large, keep only indices
with open(OUT / "size_clusters.json", "w", encoding="utf-8") as f:
 json.dump({"short": short, "medium": medium, "long": long, "epic": epic}, f, indent=2)
with open(OUT / "delivery_clusters.json", "w", encoding="utf-8") as f:
 json.dump({"staccato": staccato, "balanced": balanced, "narrative": narrative}, f, indent=2)

print(f" -> corpus_stats.json, size_clusters.json, delivery_clusters.json")

# ═══════════════════════════════════════════════════════════
# 2. OPENINGS (first ~300 chars)
# ═══════════════════════════════════════════════════════════
print("[2/8] Extracting openings...")

openings = {}
for name, text in corpus.items():
 opener = text[:400].strip() # first ~400 chars = ~300 chars of clean text
 # Clean up: remove leading numbers if present
 opener_clean = re.sub(r'^\d+\s*', '', opener)
 openings[name] = opener_clean

# Cluster by first-sentence pattern
hook_patterns = defaultdict(list)
for name, op in openings.items():
 first_sent = sentences(op)[0] if sentences(op) else ""

 if re.search(r'\b(?:years?|decades?)\s+ago\b', first_sent, re.I):
  hook_patterns["time_anchor"].append(name)
 elif re.search(r"I (?:still )?remember|I'll never forget", first_sent, re.I):
  hook_patterns["memory_hook"].append(name)
 elif re.search(r"I(?:'ve)? spent|I(?:'ve)? used|I(?:'ve)? been", first_sent, re.I):
  hook_patterns["credibility_statement"].append(name)
 elif re.search(r"(?:what if|imagine|picture this)", first_sent, re.I):
  hook_patterns["hypothetical"].append(name)
 elif re.search(r"(?:most|every|nobody|everybody|90%|\d+%)", first_sent, re.I):
  hook_patterns["generalization_hook"].append(name)
 elif re.search(r'\b(?:question|ask)\b.*\?$', first_sent, re.I):
  hook_patterns["question_hook"].append(name)
 elif re.search(r"\b(?:Let me|I'm going to|I want to)\s+(?:tell|show|share|walk|teach)", first_sent, re.I):
  hook_patterns["promise_hook"].append(name)
 elif re.search(r"(?:you know|have you ever|you've probably)", first_sent, re.I):
  hook_patterns["relatability_hook"].append(name)
 else:
  hook_patterns["other"].append(name)

# Save individual openings as fragments
openings_dir = OUT / "openings"
openings_dir.mkdir(exist_ok=True)
for name, text in openings.items():
 (openings_dir / f"{name}.txt").write_text(text, encoding="utf-8")

with open(OUT / "hook_pattern_summary.json", "w", encoding="utf-8") as f:
 summary = {k: {"count": len(v), "samples": v[:15]} for k, v in sorted(hook_patterns.items(), key=lambda x: -len(x[1]))}
 json.dump(summary, f, indent=2)

print(f" -> {len(openings)} opening fragments + hook_pattern_summary.json")
for k, v in sorted(hook_patterns.items(), key=lambda x: -len(x[1])):
 print(f"  {k}: {len(v)}")

# ═══════════════════════════════════════════════════════════
# 3. CLOSINGS (last ~500 chars)
# ═══════════════════════════════════════════════════════════
print("[3/8] Extracting closings...")

closings = {}
cta_patterns = defaultdict(list)
for name, text in corpus.items():
 closer = text[-600:].strip()
 closings[name] = closer

 if re.search(r'(?:DM|message)\s+(?:me|us)\b', closer, re.I):
  cta_patterns["DM_cta"].append(name)
 elif re.search(r'(?:click|link)\s*(?:here|below|in the description)', closer, re.I):
  cta_patterns["click_cta"].append(name)
 elif re.search(r'(?:comment|leave a comment|let me know)\s*(?:below|in the comments)', closer, re.I):
  cta_patterns["comment_cta"].append(name)
 elif re.search(r'(?:subscribe|hit.*subscribe|smash.*button)', closer, re.I):
  cta_patterns["subscribe_cta"].append(name)
 elif re.search(r'(?:free|download|get.*(?:guide|playbook|pdf|template))', closer, re.I):
  cta_patterns["freebie_cta"].append(name)
 elif re.search(r'(?:share|send this|tag someone)', closer, re.I):
  cta_patterns["share_cta"].append(name)
 elif re.search(r'(?:watch|check out).*(?:video|next|here)', closer, re.I):
  cta_patterns["watch_next_cta"].append(name)
 else:
  cta_patterns["soft_close"].append(name)

closings_dir = OUT / "closings"
closings_dir.mkdir(exist_ok=True)
for name, text in closings.items():
 (closings_dir / f"{name}.txt").write_text(text, encoding="utf-8")

with open(OUT / "cta_pattern_summary.json", "w", encoding="utf-8") as f:
 summary = {k: {"count": len(v), "samples": v[:15]} for k, v in sorted(cta_patterns.items(), key=lambda x: -len(x[1]))}
 json.dump(summary, f, indent=2)

print(f" -> {len(closings)} closing fragments + cta_pattern_summary.json")
for k, v in sorted(cta_patterns.items(), key=lambda x: -len(x[1])):
 print(f"  {k}: {len(v)}")

# ═══════════════════════════════════════════════════════════
# 4. N-GRAM MINING (2–5 word phrases)
# ═══════════════════════════════════════════════════════════
print("[4/8] Mining n-grams...")

# Join all text
all_text = ' '.join(corpus.values())
words = [w.lower().strip('.,;:!?()[]{}"\'') for w in all_text.split() if len(w.strip('.,;:!?()[]{}"\'')) > 0]

# Focus on meaningful n-grams (skip very common words)
stopwords = set("the a an and or but in on at to for of with by from up about "
    "is are was were be been being have has had do does did will would "
    "shall should may might must can could it its i me my we us our "
    "you your he she his her they them their that this these those "
    "what which who whom when where why how if then than so as if "
    "just like really very all some any no not too also only more "
    "here there now get got getting go going went".split())

def is_meaningful(ngram):
 """An n-gram is interesting if it's not just stopwords."""
 content_words = [w for w in ngram.split() if w not in stopwords and len(w) > 1]
 return len(content_words) >= 1

# Collect frequencies
ngram_counts = {n: Counter() for n in [2, 3, 4, 5]}
for n in [2, 3, 4, 5]:
 for i in range(len(words) - n + 1):
  gram = ' '.join(words[i:i+n])
  if is_meaningful(gram):
   ngram_counts[n][gram] += 1

ngram_result = {}
for n in [2, 3, 4, 5]:
 top = ngram_counts[n].most_common(200)
 # Filter to phrases that appear at least 10 times
 filtered = [(phrase, count) for phrase, count in top if count >= 10]
 ngram_result[f"{n}-grams"] = filtered[:100]
 print(f" {n}-grams: top 3 → {filtered[:3]}")

with open(OUT / "ngrams_ranked.json", "w", encoding="utf-8") as f:
 json.dump(ngram_result, f, indent=2, ensure_ascii=False)

# Extract candidate "oral signatures" — 3-grams that look like speech patterns
oral_sigs = []
for phrase, count in ngram_counts[3].most_common(500):
 if count >= 15:
  # Look for: framing language, transitions, interaction cues
  if any(kw in phrase for kw in ["here's", "what if", "number one", "how many",
           "i'm going to", "you know what", "let me",
           "say yes", "make some", "you guys",
           "the thing is", "that's why", "so here's",
           "i've learned", "i've discovered", "i believe",
           "the truth is", "here's the", "the key is",
           "my promise", "the future", "you need to",
           "you have to", "you don't have", "anybody else",
           "does that make", "think about", "write this down",
           "pro tip", "level up", "now here's"]):
   oral_sigs.append((phrase, count))

oral_sigs.sort(key=lambda x: -x[1])
with open(OUT / "oral_signatures.json", "w", encoding="utf-8") as f:
 json.dump(oral_sigs[:100], f, indent=2)

print(f" -> ngrams_ranked.json + oral_signatures.json ({len(oral_sigs)} oral patterns)")

# ═══════════════════════════════════════════════════════════
# 5. INTERACTION DENSITY
# ═══════════════════════════════════════════════════════════
print("[5/8] Interaction density analysis...")

interaction_markers = [
 r'\bsay yes\b', r'\banybody\s+else\b', r'\bshow of hands\b',
 r'\bmake some noise\b', r'\byou guys\b', r'\bdoes that make sense\b',
 r'\byou know what i(''m| am) (talking|saying)\b', r'\bwrite this down\b',
 r'\bhow many of you\b', r'\bwho in here\b', r'\bscream it out\b',
 r'\blet me hear you\b', r'\byou(''ve| have) probably\b',
 r'\bI(''m| am) (just )?curious\b', r'\banybody\?$', r'\byou all have\b',
 r'\bthink about it for (yourself|you)\b', r'\bam I the only one\b',
 r'\bso far so good\b', r'\byou guys get it\b', r'\bcan I get an amen\b',
 r'\byou(''re| are) laughing\b', r'\bare you with me\b',
]

interaction_map = {}
for name, text in corpus.items():
 file_interactions = []
 for pattern in interaction_markers:
  for m in re.finditer(pattern, text, re.I):
   # Capture context: 100 chars before and after
   start = max(0, m.start() - 100)
   end = min(len(text), m.end() + 100)
   ctx = text[start:end].replace('\n', ' ').strip()
   file_interactions.append({
    "marker": m.group(),
    "position_pct": round(m.start() / len(text) * 100, 1),
    "context": ctx,
   })

 if file_interactions:
  interaction_map[name] = {
   "count": len(file_interactions),
   "density_per_1k": round(len(file_interactions) / (len(text.split()) / 1000), 2),
   "instances": file_interactions,
  }

# Aggregate stats
all_densities = [v["density_per_1k"] for v in interaction_map.values()]
all_counts = [v["count"] for v in interaction_map.values()]

interaction_summary = {
 "files_with_interactions": len(interaction_map),
 "files_without_interactions": len(corpus) - len(interaction_map),
 "avg_interactions_per_file": round(sum(all_counts) / max(len(all_counts), 1), 1),
 "max_interactions_in_file": max(all_counts) if all_counts else 0,
 "avg_density_per_1k_words": round(sum(all_densities) / max(len(all_densities), 1), 2),
 "top_markers": [],
}

# Most common markers across all files
marker_counter = Counter()
for info in interaction_map.values():
 for inst in info["instances"]:
  marker_counter[inst["marker"].lower()] += 1
interaction_summary["top_markers"] = marker_counter.most_common(30)

with open(OUT / "interaction_map.json", "w", encoding="utf-8") as f:
 # Save summary + per-file data (keep it compact)
 json.dump({
  "summary": interaction_summary,
  "per_file": {k: {"count": v["count"], "density": v["density_per_1k"], "instances": v["instances"]}
      for k, v in sorted(interaction_map.items(), key=lambda x: -x[1]["count"])},
 }, f, indent=2, ensure_ascii=False)

print(f" -> interaction_map.json")
print(f"  {len(interaction_map)} files with interactions, avg {interaction_summary['avg_interactions_per_file']:.1f}/file")
print(f"  Top markers: {interaction_summary['top_markers'][:5]}")

# ═══════════════════════════════════════════════════════════
# 6. FRAMEWORK NAMING PATTERNS
# ═══════════════════════════════════════════════════════════
print("[6/8] Extracting framework names...")

framework_patterns = [
 # "the X principle/method/ladder/loop/framework/system"
 r'(?:the|my|our|a)\s+([A-Za-z\s]{1,40}?)\s+(principle|method|ladder|loop|framework|system|playbook|formula|rule|law|code|hack|secret|trick|technique)',
 # "I call it the X"
 r'(?:I|we|they)\s+call\s+(?:it|this)\s+(?:the\s+)?([A-Za-z\s]{1,40}?)(?:principle|method|ladder|loop|framework|system|playbook|formula|rule|law|code)?',
 # Numbered frameworks: "The 3 X of Y" / "X number one is"
 r'(?:the|my)\s+(\d+)\s+([A-Za-z\s]{1,40}?)\s+(?:of|for|to)\s+([A-Za-z\s]{1,30})',
 # Introduced concepts: "I call this X"
 r'(?:I|I\'ve|we)\s+call\s+(?:this|it)\s+["\']?(?:the\s+)?([A-Za-z\s]{2,25}?)(?:principle|method|ladder|loop)?["\']?(?:\s*[,\.])',
]

framework_names = []
for name, text in corpus.items():
 for pat in framework_patterns:
  for m in re.finditer(pat, text, re.I):
   full = m.group(0).strip()
   if len(full) > 10:
    framework_names.append({
     "file": name,
     "match": full,
     "position_pct": round(m.start() / max(len(text), 1) * 100, 1),
    })

# Group similar framework mentions
framework_counter = Counter(f["match"] for f in framework_names)

with open(OUT / "frameworks_raw.json", "w", encoding="utf-8") as f:
 json.dump({
  "total_mentions": len(framework_names),
  "unique_frameworks": len(framework_counter),
  "top_frameworks": framework_counter.most_common(100),
  "all_instances": framework_names,
 }, f, indent=2, ensure_ascii=False)

print(f" -> frameworks_raw.json: {len(framework_names)} mentions, {len(framework_counter)} unique")
print(f"  Top: {framework_counter.most_common(10)}")

# ═══════════════════════════════════════════════════════════
# 7. TRANSITION DETECTOR
# ═══════════════════════════════════════════════════════════
print("[7/8] Detecting transition phrases...")

# At paragraph boundaries, extract the first sentence of paragraphs 2+
transition_candidates = Counter()

for name, text in corpus.items():
 paras = paragraphs(text)
 for i, para in enumerate(paras):
  if i == 0:
   continue
  first_sent = sentences(para)
  if first_sent:
   ts = first_sent[0][:120].strip()
   # Only capture if it looks like a transition
   if re.search(r'^(?:Now|So|But|And|Here\'s|The|See|Look|Number|Let|Think|What|That\'s|This is|Because|'
       r'Next|First|Second|Third|Lastly|Finally|Also|Plus|In fact|Anyway|'
       r'Alright|Okay|All right|You see|Remember|Imagine|Picture)', ts, re.I):
    transition_candidates[ts] += 1

# Keep only repeated transitions (at least 3 occurrences)
repeated_transitions = [(t, c) for t, c in transition_candidates.items() if c >= 3]
repeated_transitions.sort(key=lambda x: -x[1])

with open(OUT / "transitions_raw.json", "w", encoding="utf-8") as f:
 json.dump({
  "total_candidates": len(transition_candidates),
  "repeated_transitions": len(repeated_transitions),
  "top_transitions": repeated_transitions[:100],
 }, f, indent=2, ensure_ascii=False)

print(f" -> transitions_raw.json: {len(repeated_transitions)} repeated transitions")
print(f"  Top: {repeated_transitions[:10]}")

# ═══════════════════════════════════════════════════════════
# 8. STRATIFIED SAMPLER
# ═══════════════════════════════════════════════════════════
print("[8/8] Stratified sampling...")

# Strategy: ensure coverage across
# a) Size buckets (short/medium/long/epic)
# b) Delivery style (staccato/balanced/narrative)
# c) Time period (file number as proxy: 0001-0200 early, 0201-0400 mid, 0401+ late)
# d) Hook type diversity

def extract_number(slug_name):
 """Extract numeric prefix from filename like '0001_sL5hPovH1vU'"""
 m = re.match(r'(\d+)', slug_name)
 return int(m.group(1)) if m else 0

# Build multidimensional strata
strata = defaultdict(list)
for name in corpus:
 num = extract_number(name)
 size_cat = "short"
 if name in medium:
  size_cat = "medium"
 elif name in long:
  size_cat = "long"
 elif name in epic:
  size_cat = "epic"

 style_cat = "balanced"
 if name in staccato:
  style_cat = "staccato"
 elif name in narrative:
  style_cat = "narrative"

 period = "early" if num <= 200 else ("mid" if num <= 400 else "late")

 strata[f"{period}_{size_cat}"].append(name)

# Goal: 30 total, weighting toward larger files (more content to analyze)
selected = set()

# Priority 1: at least 1 from each stratum
for stratum, names in strata.items():
 if names:
  selected.add(names[0])

# Priority 2: cover all hook types
for hook_type, names in hook_patterns.items():
 # Pick the largest file in each hook type
 candidates = [(n, struct_stats[n]["total_chars"]) for n in names if n in struct_stats]
 candidates.sort(key=lambda x: -x[1])
 if candidates:
  selected.add(candidates[0][0])

# Priority 3: fill up to 35 with largest remaining
remaining_slots = 35 - len(selected)
if remaining_slots > 0:
 rest = [(n, struct_stats[n]["total_chars"]) for n in corpus if n not in selected]
 rest.sort(key=lambda x: -x[1])
 for name, _ in rest[:remaining_slots]:
  selected.add(name)

# Build sample manifest with metadata
sample_manifest = []
for name in sorted(selected):
 num = extract_number(name)
 sample_manifest.append({
  "file": name,
  "num": num,
  "size_bytes": struct_stats[name]["total_chars"],
  "words": struct_stats[name]["total_words"],
  "period": "early" if num <= 200 else ("mid" if num <= 400 else "late"),
  "hook_type": next((ht for ht, names in hook_patterns.items() if name in names), "unknown"),
  "cta_type": next((ct for ct, names in cta_patterns.items() if name in names), "unknown"),
  "delivery": "staccato" if name in staccato else ("narrative" if name in narrative else "balanced"),
 })

with open(OUT / "sample_manifest.json", "w", encoding="utf-8") as f:
 json.dump({
  "total_selected": len(sample_manifest),
  "samples": sample_manifest,
 }, f, indent=2, ensure_ascii=False)

# Also copy selected files to samples dir for easy access
samples_dir = OUT / "samples"
samples_dir.mkdir(exist_ok=True)
for s in sample_manifest:
 src_path = SRC / f"{s['file']}.md"
 if src_path.exists():
  import shutil
  shutil.copy(src_path, samples_dir / f"{s['file']}.md")

print(f"\n -> sample_manifest.json + {len(sample_manifest)} sample files copied")
print(f"  Size distribution: {Counter(s['period'] for s in sample_manifest)}")
print(f"  Hook coverage: {Counter(s['hook_type'] for s in sample_manifest)}")

# ── Final summary ───────────────────────────────────────
print("\n" + "=" * 60)
print("SESSION 1 COMPLETE")
print("=" * 60)
print(f"Output directory: {OUT}")
print("\nArtifacts produced:")
for f in sorted(OUT.rglob("*")):
 if f.is_file() and f.suffix in ('.json', '.txt'):
  size_kb = f.stat().st_size / 1024
  print(f" {f.relative_to(OUT)} ({size_kb:.0f} KB)")
print(f"\nTotal corpus: {len(corpus)} files, {overview['total_words']:,} words")
