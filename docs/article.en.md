# Dissecting the macOS "Summarize" Button: A Full Reverse-Engineering of Summary Service

> From a pile of assembly instructions to a Python reimplementation that matches the system's output byte for byte. There were detours and misreadings along the way — and at the end, a 12-file regression report card.

## A quiet little system service

Buried in the macOS Services menu sits an ancient feature: select some text, right-click → Services → "Summarize". It has existed since the Mac OS X days, with a UI austere enough to pass for a last-century artifact, yet it has quietly done its job for twenty years: give it an article, and it hands you back a plausible-looking summary.

The question is, how does it actually "think"? A machine-learning model, or some primordial rule set?

With the bundle contents of `/System/Library/Services/Summary Service.app` in front of me, the answer had to be dug out of the binary.

## Act I: The shell

Cracking the app open brought a small disappointment first: `Summary Service.app` itself is just a shell. Its code is tiny — receive text, call an API, display the result. The real algorithm hides inside the **SearchKit** framework in the system dyld shared cache. Yes, the same search-engine framework that powers Spotlight.

Worth a side note: the `SKSummary` family is nothing new — it's a public SearchKit API dating back to the Carbon era. Summary Service merely wraps it in a service shell. That also explains the design's thoroughly pre-neural IR temperament.

This was the first big clue. Text summarization on macOS is, at its core, **a search engine querying itself**.

What does that mean? An analogy. Imagine walking into a library, wanting "the most important sentences of this article." A plain approach: make an index card for every sentence, recording which words it contains; then take the *entire article* as a search query and ask the card catalog — which sentences are most similar to "the full text"? The sentences that best match the whole are naturally the best summary candidates.

That is the entire core idea of Summary Service, known in the trade as **extractive summarization**. It doesn't understand semantics and never writes a new sentence; it scores every sentence and picks the top scorers verbatim. The pipeline is four steps: split the text into sentences and terms; build a tiny in-memory inverted index over the sentences, just like a search engine indexing web pages; run the full document as a ranked query against that mini index; then sort by score, take the top N, and stitch them back in original order.

## Act II: The formula in lldb

The idea was easy to guess; the formula had to be pried out. The ranking math is buried in SearchKit's assembly, where static disassembly shows only an ocean of SIMD instructions. So I switched to dynamic analysis: set lldb breakpoints on the key functions and pulled the intermediate data out of memory, one piece at a time.

The call chain revealed itself under tracing:

```
VectorAccessor::RankedSearch
  → ComputeDocTFMaps        (per-sentence term-frequency maps)
  → ComputeTermScaleFactors (6 calls recorded in this trace — the idf computation)
  → AddHit                  (dot-product accumulation)
```

Cross-checking the captured numbers by hand yielded the full scoring formula. For sentence $s$:

$$\text{score}(s) = \frac{\sum_t q(t)\, w(t)}{\sqrt{\sum_t w(t)^2}}$$

where:

- $w(t) = \text{idf}(t)\cdot\ln(1+\text{tf})$ — the in-sentence weight, tf being the term's frequency within the sentence;
- $q(t) = \text{idf}(t)\cdot\ln(1+\text{qtf}_t)\,/\,|Q|$ — the query weight, qtf being the term's frequency in the *whole document*, $|Q|$ the query vector's norm;
- $\text{idf}(t) = 1 + \ln(N/\text{df}(t))$ — N the total sentence count, df the number of sentences containing the term.

Anyone familiar with information retrieval will recognize it instantly: classic **TF-IDF cosine similarity** — every sentence measuring its angle against the "whole document" query.

Two details are worth pointing out. First, term frequency is sublinearly compressed with $\ln(1+\text{tf})$: a word appearing twice in a sentence doesn't double its weight, it multiplies by $\ln 3 \approx 1.1$. Repeating a word yields diminishing returns — much like listening to someone hammer the same point: the second hearing carries far less information than the first. Second, the implementation: when tf or df is no more than 9, the code reads from a 10-entry lookup table and only calls a real `logf` beyond that. Twenty-year-old code — save a logarithm wherever you can.

The default summary length turned out to be a logarithmic curve:

$$k = \max\big(1,\ \lfloor 3.0 \times \ln n \rfloor\big),\quad n=\text{sentence count}$$

A 20-sentence article gets 8 sentences by default; a 6-sentence one gets 5. The log curve keeps short texts from being guillotined down to a headline. Dragging the slider in the Summary window switches to a linear formula, $k = \max\big(1,\ \lfloor n \times \text{pct} \rfloor\big)$ — always keeping at least one sentence.

A lesson worth recording here. I initially read this constant from the assembly as 2.0; only after measuring the produced sentence counts on texts of different lengths — which stubbornly refused to match — did I realize an address misalignment had fooled me. Both architectures actually carry 3.0. In reverse engineering, dynamic measurement beats static guesswork. I paid for that sentence with a redo.

## Act III: Its counterintuitive "quirks"

The formula is only the skeleton. What made the reimplementation genuinely hard was the old algorithm's collection of quirks — each had to be pinned down with its own dedicated probe.

It does **no stopword removal**. Feed it sentences made purely of function words alongside sentences full of content words, and a function-word sentence can still take first place. There is no notion of "empty words" here: rarity is the only virtue, even if the word is "the".

It does **no stemming**. `runs` and `running` are complete strangers to it. **Digits are first-class terms** — `1995` ranks equal with `zebra`, and even a single-digit `7` counts.

**Case is folded** (`Apple` and `apple` are the same word), and **single-character words are indexed** — `I` is not noise. These two took a purpose-built "decisive probe" to confirm: construct a text where the "folding" and "sensitive" hypotheses predict entirely different rankings, and let the system vote.

The sentence segmenter has a notorious trap: CFStringTokenizer **refuses to break** when a period is followed by a lowercase letter — it suspects an abbreviation. So `"...beta. alpha..."` counts as one sentence. Several of my probes capsized on this rock. The house rule became: every test sentence starts with a capital letter. Don't argue with it.

**Ties go to the later sentence.** This was settled with 8 structurally identical sentences (4 mutually distinct words each): the system returned the clean ranking `[8,7,6,5,4,3,2,1]` — a perfect reversal, no ambiguity (the 3-sentence version kept in the corpus likewise converges to `[3,2,1]`).

The biggest surprise was **two unwritten tokenization rules**. During regression, two corpus files had rankings that just wouldn't line up, with gaps far too large to be floating-point error. A "term-sharing probe" finally forced out the truth: **decimals are split at the dot** — `3.5` is indexed as `3` and `5`; **e-mail addresses split at the @ but the domain stays whole** — `admin@example.com` becomes `admin` and `example.com`, while a bare domain `example.com` gets split into `example` and `com`. Why does the same string split or not depending on context? Don't ask. Historical baggage.

## Act IV: OCD in the output format

Even the final summary string's assembly has rules — byte-level rules. Each sentence's internal representation **keeps its original trailing whitespace**; the space after a period belongs to the preceding sentence. In a summary, two **adjacent** sentences get 2 extra spaces between them (3 total with the inherited one). When sentences were **skipped** in between, an ellipsis plus two spaces is inserted. **Across paragraphs**, the separator becomes `"\n\n..."` — and the ellipsis is *not* followed by spaces.

So a `k=2` summary can look like this:

```
A fisherman mended his nets by hand. ...  By noon the catch would be sold.
```

That ellipsis is not rhetoric; it's the algorithm honestly telling you, "I skipped something between these two sentences." A small kindness left by some engineer twenty years ago.

## Act V: The regression — 12 files on the track

With every rule pinned, I built three tools into a verification loop. `sk_dump` calls the system `SKSummary` and prints the sentence count, per-sentence ranks, sentence texts, and the k=1..8 summary strings — the gold standard. `pysummary.py` is the complete Python reimplementation: segmentation, tokenization, scoring, ranking, assembly. `compare.py` diffs the two line by line across the corpus.

The corpus has 12 files covering every pressure point I could think of: plain prose, repeated terms, tie constructions, multiple paragraphs, mixed-case numbers, news-style text, an abbreviation barrage, quotes and semicolons, a 20-sentence long text, Chinese, hyphens and e-mail addresses, and an all-tie construction.

**Final report card: 9 of 12 byte-identical.** Per-sentence ranks, sentence boundaries, summary strings — not one byte out of place.

The remaining three deserve individual hearings.

**Two differ only on mathematically exact ties** (04 paragraphs, 09 long text). Take 04: it actually contains *two* tied pairs (s0/s3 and s1/s4) — within each pair, the term multisets are fully isomorphic, right down to identical floating-point sums. Interestingly, the system's ordering of s0/s3 agrees with mine, while s1/s4 came out flipped — a deterministic tie-break rule would have gone the same way for both pairs, so the inconsistency is itself the best evidence for noise. The most plausible explanation is the system's internal float accumulation order: floating-point addition is not associative, and term traversal order plus vectorized dot-product paths can nudge two mathematically equal sums apart by ±1 ulp. I simulated the whole float32 pipeline under several hypothesized accumulation orders and never reproduced the system's direction; I filed it as "float details tied to internal traversal/accumulation order" and stopped digging. These deviations only affect mathematically exact ties — a measure-zero event in real texts — so they are classified as known noise.

**One is Chinese.** Segmentation at `。！？` posed no problem, but Chinese word segmentation is dictionary-grade (`委员会/在/周二/上午/举行/了/会议`), and that dictionary is Apple's private black box. So I validated from a different angle: feed the tokens produced by the system's own public tokenizer, CFStringTokenizer, into my scorer — the resulting ranks `[3,2,6,5,1,4]` matched the system exactly. Strictly speaking, this proves the scoring formula is *compatible* with that token stream; it cannot prove SearchKit uses the identical token sequence internally. Python could in principle call CFStringTokenizer directly to align with the public segmentation behavior, but not with the indexer's private lexicon and its cross-version drift. This is the one gap this article leaves open.

## So, what is it actually thinking?

The complete portrait of Summary Service: an extractive summarizer living inside a search engine. It indexes sentences into a mini inverted index, queries it with the full document, scores every sentence by TF-IDF cosine, and stitches back the top $\lfloor 3\ln n \rfloor$ sentences in original order. No stopword removal, no stemming, digits welcome, case folded, later sentence wins ties, ellipses mark the skips.

No neural networks, no semantic understanding — and yet, looking back, there is a certain austere elegance to this last-century design. It believes exactly one thing: *"the sentences that best represent the whole are the ones most similar to it."* As an answer to the word "summary", that assumption is almost brutally simple — and surprisingly effective. It still sits in the macOS context menu today, twenty-year-old lookup tables and all, earnestly scoring every paragraph it meets.

And its mind? We verified it with 12 files — the byte-for-byte kind of verification.

---

*All conclusions in this article were validated through lldb dynamic analysis and controlled experiments, on macOS 26.5.2 (arm64). Apple does not guarantee these private behaviors remain stable across versions — re-verify before generalizing. The reimplementation and regression corpus live in this repository (`pysummary.py`, `sk_dump.c`, `compare.py`, `corpus/`); feel free to rerun everything.*
