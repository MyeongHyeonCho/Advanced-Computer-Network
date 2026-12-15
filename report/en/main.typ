// English edition of the RTX 5090 study. Rebuild with python -m report.build --english.
#let ink = rgb("142F48")
#let teal = rgb("00766D")
#let orange = rgb("B34427")
#let gray = rgb("4D6477")
#let pale = rgb("D7E3E7")
#let wash = rgb("F2F6F8")
#let mint = rgb("E8F5F0")
#let body = ("Noto Sans", "DejaVu Sans")
#let data = json("tables.json")
#set document(date: none, title: "Burst-Aware Expert Placement for MoE Inference", author: ("Hyeonseo Kim", "Myeonghyeon Cho", "Taejoon Han"), keywords: ("OLMoE","CVaR","Expert parallelism","All-to-all"))
#set text(font: body, size: 10.6pt, lang:"en", fill:ink, tracking:-.08pt)
#set par(leading: .62em, spacing:.83em, justify:false)
#set page(paper:"a4", margin:(x:19mm,top:22mm,bottom:20mm),
  header: context [
    #set text(size:8.2pt, fill:gray, tracking:.12pt)
    #text(weight:"bold",fill:teal)[ADVANCED COMPUTER NETWORK]
    #h(1fr) #text(weight:"bold")[COURSE PROJECT] #h(.6em) 2026
    #v(5pt)
    #line(length:100%, stroke:.7pt+pale)
  ],
  footer: context [
    #line(length:100%, stroke:.7pt+pale)
    #v(4pt)
    #text(size:8.1pt,fill:gray)[Burst-Aware Expert Placement for MoE Inference]
    #h(1fr)#text(size:8.5pt,weight:"bold",fill:teal)[#(if counter(page).get().first() < 10 { "0" } else { "" })#counter(page).display()]#text(size:8.5pt,fill:gray)[ #h(3pt) \/  #counter(page).final().first()]
  ])
#show strong: it => text(weight:"bold", fill:ink, it.body)
#show raw: it => text(font:("DejaVu Sans Mono","DejaVu Sans"),size:8.5pt,fill:teal,it)
#show heading.where(level:1): it => block(above:0pt,below:9pt)[#text(size:20pt,weight:"bold",tracking:-.5pt,it.body)]
#show heading.where(level:2): it => block(above:14pt,below:7pt)[#text(size:13.4pt,weight:"bold",tracking:-.25pt,it.body)]
#let tag(t) = block(above:0pt,below:9pt)[#text(size:8.6pt,weight:"bold",fill:teal,tracking:.7pt,t)]
#let lead(t) = block(above:1pt,below:12pt)[#set par(leading:.6em)
  #text(fill:gray,size:10.85pt,t)]
#let cap(t) = block(above:4pt,below:10pt)[#set par(leading:.56em)
  #text(size:9.05pt,fill:gray,t)]
#let note(title,t,alert:false) = block(width:100%,inset:(x:11pt,y:9pt),above:10pt,below:9pt,
  fill:if alert {rgb("FFF3ED")} else {mint},stroke:(left:2.1pt+(if alert {orange} else {teal}) ))[
    #set par(leading:.57em,spacing:4pt)
    #text(size:10.1pt,weight:"bold",fill:if alert {orange} else {teal},title)
    #parbreak()
    #text(size:9.85pt,t)
]
#let graph(n,w:100%) = block(above:7pt,below:2pt,width:100%)[#align(center)[#image("fig/"+n+".svg",width:w)]]
#let tab(head,rows,cols,hi:-1,sz:9pt,pad:6.5pt,al:false) = block(width:100%,above:7pt,below:6pt)[
  #set par(leading:.52em)
  #set text(size:sz,tracking:-.08pt)
  #table(
    columns:cols,
    align:(x,y)=> (if x==0 or al {left} else {right}) + horizon,
    stroke:(x,y)=>(bottom:.43pt+pale),
    inset:(x:4.6pt,y:pad),
    fill:(x,y)=>if y==0 {ink} else if x==hi {mint} else if calc.even(y) {wash} else {white},
    ..head.map(v=>text(fill:white,weight:"bold",size:sz - .22pt,v)),
    ..rows.map(row=>row.enumerate().map(((i,v))=> text(weight:if i==hi or i==0 {"bold"} else {"regular"},fill:if i==hi {teal} else {ink},v))).flatten()
  )
]
#let ref(i,url,txt) = block(above:6pt,below:6pt)[#set par(leading:.44em)
  #grid(columns:(23pt,1fr),[#text(fill:teal,weight:"bold",size:8.7pt)[#i]], [#text(size:8.8pt,link(url,txt))])]
#let sec(k,t,subtitle) = {tag(k);heading(level:1,t);lead(subtitle)}
#let gap = v(1fr)

#tag[FINAL REPORT   /   EXPERT PARALLELISM]
#block(above:7pt,below:10pt)[#text(size:20.4pt,weight:"bold",tracking:-.52pt)[Burst-Aware Expert Placement for MoE Inference]]
#text(size:12.6pt,weight:"medium",fill:teal)[Gradient-Based Optimization of All-to-All Network Tail Latency]
#v(8pt)
#grid(columns:(1fr,1.15fr,1fr), gutter:10pt,
  [*Hyeonseo Kim* #h(3pt) #text(size:9pt,fill:gray)[20265514]],
  [*Myeonghyeon Cho* #h(3pt) #text(size:9pt,fill:gray)[20265375]],
  [*Taejoon Han* #h(3pt) #text(size:9pt,fill:gray)[20255648]])
#v(6pt)
#line(length:100%, stroke:1pt+ink)
== Abstract
A mixture-of-experts (MoE) model activates only a few experts per token. When many tokens select the same experts at once, traffic can converge on a single link. The last message may then arrive later even if the total traffic stays the same. We held OLMoE’s routing decisions fixed and studied how the choice of expert placement affects communication latency.

We recorded 32,768 decode tokens from 512 requests on one RTX 5090 and replayed communication across four virtual ranks. We varied the request assignment, batch size, and network topology. *Tail*, which minimizes the mean of the highest 5% of per-window costs, reduced the *mean of per-layer p95 latencies by 1.07–4.07% across all eight scenarios* relative to *Demand*, which optimizes for average demand.
#gap
== How much does Tail change communication latency?
#graph("effects")
#cap[*Figure 1.* Reduction in mean per-layer p95 with Tail. Points show held-out estimates. Horizontal lines show 95% intervals from paired resampling of request batches. Positive values favor Tail. Row labels give the virtual batch size. Circles indicate the uniform fabric and squares the shared fabric.]
The largest reduction came with requests pinned by domain, shared uplinks, and a batch of 16. Mean per-layer p95 fell from 23.17 μs with Demand to 22.23 μs with Tail. Across the 16 layers, Tail was faster in 14, tied in two, and slower in none.
#gap
#note([When does a tail objective help?], [Trace minimizes the average cost across windows. Tail had a lower p95 than Trace in all four shared-fabric scenarios and in none of the four uniform-fabric scenarios. Only Pinned · Shared · 16 had a 95% interval entirely above zero for the reduction relative to Trace (0.91–2.69%).])
#cap[*Scope.* We measured routing, memory use, and single-expert execution time on one GPU. Network times come from replaying contention among four virtual ranks. End-to-end latency and throughput on four physical GPUs remain unmeasured.]

#pagebreak()
#sec([01A   /   WORKLOAD], [Separating routing from placement], [We keep the router’s expert choices fixed. Moving an expert to a different rank changes the network path for the same computation.])
== From a token to a remote expert
The router selects a subset of experts for each token. We call each participant in the exchange a *rank*. The *source rank* holds the input activation. The *owner rank* stores the selected expert. If they differ, the source sends the activation to the owner (dispatch) and receives the result (combine). Multiple ranks exchange messages concurrently.

We captured decisions from OLMoE’s trained router #text(fill:teal)[[1, 2]]. Each request maintained its own context and key–value (KV) cache within the inference batch. We split the data by request ID before forming virtual batches so that all tokens from a request stayed in the same split.
#tab(("Stage","Configuration","Observation or check"),(
  ("Input","256 GSM8K problems and 256 MBPP Python solutions","512 distinct 24-token prefixes [5, 6]"),
  ("Model","OLMoE-1B-7B-0924 · BF16 · 16 layers","Top 8 of 64 experts per layer"),
  ("Decoding","Greedy token selection with a KV cache","64 steps per request, excluding prefill"),
  ("Trace","Request × step × layer × selection order","512 × 64 × 16 × 8 = 4,194,304 choices"),
  ("Check","Observed internal top-k indices at all 64 steps","All 4,194,304 IDs matched in order"),
), (58pt,1.29fr,1fr),al:true,sz:8.65pt,pad:5.4pt)
#cap[*Table 1.* MBPP prefixes came from reference solutions. Two requests produced an end-of-sequence token. We continued decoding to maintain a fixed workload. We did not evaluate the quality of generated answers.]
#gap
== Disjoint calibration, validation, and test sets
#tab(("Split","Math","Code","Requests","B = 16 batches / windows","B = 64 batches / windows"),(
  ("Calibration","96","96","192","12 / 768","3 / 192"),
  ("Validation","32","32","64","4 / 256","1 / 64"),
  ("Test","128","128","256","16 / 1,024","4 / 256")
), (65pt,36pt,36pt,52pt,1fr,1fr),hi:3,sz:8.85pt)
#cap[*Table 2.* A window covers one batch at one decode step in one layer. Window counts are per layer. We shuffled requests within each domain using seed 20261214, then interleaved math and code in each split.]
In *Mixed*, every rank handles equal numbers of math and code requests. In *Pinned*, R0 and R1 handle math, while R2 and R3 handle code. Each rank holds B/4 requests. Sources stay fixed for all 64 steps. Both policies use identical batch membership and step alignment.
#gap
== Trace collection and verification
We first ran eight requests for two steps. The main run used the same checkpoint and a collection batch of 512, independent of the virtual replay batches of 16 and 64. At each step, we normalized router scores in FP32 and stored the top eight indices.

We repeated both runs at their original batch sizes and read the model’s internal top-k indices. All generated tokens and expert IDs matched in order at every step.
#note([Why batch size matters], [For the first eight requests, the pilot and main run selected different expert sets in 21 of 256 comparisons across two steps and 16 layers. We used a single main trace for all placements to keep routing variation out of the comparison.])

#pagebreak()
#sec([01B   /   GPU MEASUREMENTS], [Inference costs on a single GPU], [We loaded all 6.92 billion OLMoE parameters in BF16 on one NVIDIA GeForce RTX 5090. The eight-request pilot peaked at 12.93 GiB of allocated memory. The main run used a batch of 512.])
== From loading weights to decoding tokens
#tab(("Phase","Scope","Elapsed","Peak allocated","Peak reserved"),(
  ("Model loading", "Read and transfer to GPU", "1.71 s", "12.89 GiB", "12.89 GiB"),
  ("Prefill", "24 tokens per request", "0.44 s", "14.77 GiB", "14.90 GiB"),
  ("Decoding", "64 steps per request", "6.04 s", "18.63 GiB", "30.72 GiB"),
  ("Full collection", "Includes saving the trace", "8.45 s", "18.63 GiB", "30.72 GiB"),
), (86pt,1fr,60pt,84pt,84pt),sz:9.25pt,pad:6pt)
#cap[*Table 2a.* PyTorch reports peak memory separately for each phase. Allocated memory covers live tensors. Reserved memory also includes blocks cached for reuse. Each peak includes resident weights, so adding the peaks would count the same memory more than once.]
Across 64 decode steps, the median time per batch step was 88.21 ms and the p95 was 122.50 ms. During decoding, the collector processed 5,425.1 tokens/s, including route extraction and synchronization after each step. Full collection time also includes the expert benchmark below and compression of the trace.
#gap
== How input size affects one expert
#tab(("Input rows","Event p50","Event p95","p50 per row","Host p50","Host p95"),(
  ("2", "22.89", "23.06", "11.45", "31.20", "38.08"),
  ("8", "23.25", "23.41", "2.91", "31.36", "39.50"),
  ("64", "24.65", "25.29", "0.39", "32.47", "36.92"),
), (1fr,1fr,1fr,1.12fr,1fr,1fr),hi:1,sz:9.25pt,pad:6pt)
#cap[*Table 2b.* Times in μs for expert 0 in layer 8, using synthetic BF16 inputs of width 2,048. Each method used five warm-ups and 30 samples. Each CUDA event sample averages 32 consecutive calls on one stream. Each host sample times a single call with synchronization before and after it. The p50 averages the two middle values, and the p95 is the 29th value in ascending order.]
Increasing the number of rows 32-fold, from 2 to 64, increased the median event time by a factor of 1.08. Event timing includes gaps between consecutive calls and can span several kernels. We kept these measurements separate from network latency.
#gap
== How often do the CPU and GPU agree?
We compared the GPU trace with a BF16 run on a Ryzen 9 9900X using the same 512 inputs in one batch. The first generated token matched for 510 requests. All 64 generated tokens matched for 316 requests. The devices chose the same set of eight experts at 74.50% of all 524,288 routing decisions and at 92.84% of the 402,400 decisions with identical token histories.
#note([Interpreting routing differences], [BF16 rounding and tie-breaking can change the result even with identical inputs. Once the generated tokens diverge, later routing decisions depend on different contexts. We therefore report agreement both across all decisions and within matching token histories.])

#pagebreak()
#sec([02   /   NETWORK MODEL],[When does the last transfer finish?],[We exclude local transfers, aggregate the remaining traffic into one message per ordered pair of ranks, and redistribute bandwidth among flows that share a link.])
#graph("topology",w:93%)
#cap[*Figure 2.* On the shared fabric, messages crossing groups use a send port, a directional uplink, and a receive port. Traffic within a group bypasses the uplink. The uniform fabric constrains only the send and receive ports at each rank. All link rates are scenario parameters.]
== From expert selections to messages
For a given layer, let $n_(t s e)$ count the times source rank $s$ selects expert $e$ in window $t$. Let $X_(e r)$ equal 1 if rank $r$ owns expert $e$ and 0 otherwise. A BF16 activation vector occupies $2048 times 2 = 4096$ bytes. The dispatch and combine payloads in bytes are
#align(center)[$ D_(t s r) = 4096 dot bold(1)_(s != r) sum_e n_(t s e) X_(e r) , quad C_(t s r) = D_(t r s) . $]
Each selection contributes one vector, even when several experts chosen by a token share an owner. At B~=~16, the 128 selections amount to 512 KiB one way before removing local traffic. We sum the off-diagonal entries of $D$ and $C$ to count remote bytes once per transfer, regardless of hop count.
#gap
== A lower bound for search and flow replay for evaluation
*Search.* Let $b_(t l)$ be the bytes traversing link $l$ in a window and $c_l$ its capacity in bytes per second. We sum the longest link occupancy times for dispatch and combine to obtain the cost proxy $z_t$.
#align(center)[$ z_t = max_l (b_(t l)^D / c_l) + max_l (b_(t l)^C / c_l) . $]
*Evaluation.* All nonempty messages start together and incur a 2 μs startup cost. To allocate rates fairly, we raise every flow’s rate equally until a link saturates. We freeze the rates of flows on that link and continue raising the remaining rates within the residual capacity. This implements max-min fairness. We advance to the next completion, remove finished flows, and recompute rates.

Combine starts when the last dispatch finishes. Reverse links have independent capacity. We add the two phase times. Startup costs overlap within a phase, and an entirely local phase takes zero time.
#gap
== Two checks by hand
In the project guide’s two-flow example, each flow sends 1 MB. Completion takes 1 ms on independent 1 GB/s links and 2 ms on a shared link. In the two-rank example with 200 windows, two placements have equal remote volume and mean cost. One reduces the one-way p95 from 12 to 10 while raising the p50 from 8 to 10, in units of one selection’s transfer time.
#note([Why link load alone can underestimate latency], [With 1 GB/s ports and zero startup cost, R0 and R2 each send 3 kB to R1 and 1 kB to each of two other ranks. R1’s 6 kB gives a lower bound of 6 μs. During the first 3 μs, each sender serves three flows, so R1 receives only 2 kB in total. The remaining 4 kB takes another 4 μs. Replay therefore gives 7 μs.])

#pagebreak()
#sec([03   /   OPTIMIZATION],[Why the order of averaging matters],[Averaging demand hides which expert selections coincide in a window. We vary when the optimizer aggregates demand and how heavily it weights the costliest windows.])
== Three objectives
#tab(("Method","Objective","Calculation"),(
  ([Demand],[$z(overline(n))$],[Average demand by source, then compute the bottleneck cost once.]),
  ([Trace],[$1/W sum_t z_t$],[Compute each window’s bottleneck cost, then average all W costs.]),
  ([Tail],[$"CVaR"_(0.95)(z)$],[Average exactly the upper 5% of the cost distribution by mass.])
), (65pt,83pt,1fr),al:true,sz:9.25pt,pad:5.5pt)
#cap[*Table 3.* All three methods use the same link costs and load constraint. We optimize each layer independently.]
We sort the costs of $W$ windows in ascending order and take the value at rank $ceil(0.95W)$ as p95. Conditional value at risk (CVaR95) also captures how large the costs in the tail are #text(fill:teal)[[7]]. With 192 calibration windows at B~=~64, we add the nine largest costs and 0.6 of the next largest, then divide by 9.6. We split any remaining weight equally among values tied at the cutoff.

For a fixed placement, each link’s load is linear in demand. The maximum of linear functions is convex, so $z(overline(n)) <= overline(z(n))$. The inequality can be strict when the bottleneck moves between links across windows. Averaging demand first conceals these changes.
#gap
== Three placement constraints
*Ownership and capacity.* Each expert has one owner. Each rank holds 16 experts per layer. Round-robin (RR) assigns each expert to its ID modulo 4. The Load baseline processes experts in descending order of demand and assigns each to the least loaded rank with a free slot.

*Compute load.* In each window, we count all assignments per owner, including local ones, and take the maximum across ranks. We reject a placement if the p95 of this maximum exceeds the same layer’s Load baseline by more than 10%. We enforce the constraint on calibration requests.
#align(center)[$ G(X)= Q_(0.95) (max_r sum_(s,e) n_(t s e) X_(e r)) , quad G(X) <= 1.10 G(X_"Load") . $]
#gap
== Gradient updates and local swaps
*1. Initialize and project.* Start each expert’s score at 0.30 for its Load owner and zero elsewhere. Replicate each rank column of the 64 × 4 score matrix 16 times. Solve a linear assignment problem to fill all 64 slots with the highest possible total score.

*2. Estimate the gradient.* Evaluate the discrete placement’s cost on the forward pass. On the backward pass, use the log-sum-exp derivative for the link maximum and a straight-through estimator (STE) for row-wise softmax #text(fill:teal)[[8]]. Subtract each column’s mean gradient to remove the component that changes total slot counts. The smoothing temperature is 0.16384 μs, the time to send 4 KiB at 25 GB/s.

*3. Restore feasibility.* Run 64 Adam updates with learning rate 0.10, moment coefficients 0.9 and 0.999, and stabilizer $10^(-8)$. Keep the feasible placement with the lowest objective. On a load violation, revert to that placement and add 0.30 times the difference between its assignment matrix and the rejected matrix to the scores.

*4. Refine by swaps.* Propose 256 exchanges between experts on different ranks. Accept a swap only if it preserves feasibility and lowers the objective. The swap-only control starts from the same placement and proposes 320 exchanges. Rejected candidates count toward both budgets.

#pagebreak()
#sec([04   /   HELD-OUT RESULTS],[Tail outperforms Demand in all eight scenarios],[For each layer, we add dispatch and combine times in each window and take the 95th percentile. We then average the 16 layer percentiles with equal weights. The reductions below compare these averages.])
#tab(("Policy · Fabric · B","RR","Load","Demand","Trace","Tail","Reduction","95% interval"),data.main,(106pt,.74fr,.78fr,.95fr,.77fr,.77fr,1.06fr,1.25fr),hi:5,sz:8.95pt,pad:5.7pt)
#cap[*Table 4.* Mean per-layer communication p95 in μs. The last two columns give Tail’s percentage reduction relative to Demand and the paired 95% interval in percent. RR is the original round-robin placement. Table 7 replaces only the layers that violated the load constraint with their Load placements.]
#gap
== How the choice of baseline affects the result
In 128 layer comparisons, Tail had a lower p95 than Demand in 99, tied in 20, and had a higher p95 in nine. Tail also reduced mean per-layer p95 in all 24 comparisons matched by search seed, with reductions of 0.97–4.40%. These runs reuse the same test requests, so the seeds do not provide independent samples.

Against Trace, Tail’s p95 was 0.71–2.52% higher on the uniform fabric and 0.14–1.99% lower on the shared fabric. The 95% intervals favored Tail in one scenario and Trace in three. The remaining four intervals included zero.
#gap
== Remote traffic rose slightly while p95 fell
In Mixed · Shared · 16, remote assignments accounted for 74.92% of selections under Demand and 74.95% under Tail. Yet the mean per-layer p95 load on the busiest one-way link fell from 152.75 KiB to 148.75 KiB. Tail reduced communication p95 by 2.40%. Even at similar total volumes, traffic concentrated in one direction can delay the last message.
#gap
== Selecting placements before testing
Both the gradient and swap-only searches used seeds 17, 29, and 43 for all three objectives. Each seed had an equal candidate budget. Matching seeds produced the same random sequence of ranks and slots for swaps. For each method and scenario, we selected one seed for all layers by minimizing mean per-layer p95 on the validation requests. We broke ties by lower mean latency, then lower seed number, comparing times to ten decimal places.
#note([Paired resampling], [We sampled whole request batches, keeping all steps and layers together and using the same draws for each method. At B~=~16, we drew 16 batches with replacement in each of 2,000 replicates. At B~=~64, we enumerated all $4^4=256$ ordered draws from four batches. We recomputed p95 and the reduction for each draw and report the 2.5th and 97.5th percentiles.])
#cap[Intervals are conditional on the selected placements. B~=~64 provides only four independent test batches and one validation batch. These intervals do not cover refitting, changes in the model, or multiple comparisons. They cannot establish a general advantage across workloads.]

#pagebreak()
#sec([05   /   LINK CONTENTION],[Tracing a bottleneck in Pinned · Shared · 64],[Many requests contend for the shared uplink. We examine the layer with the largest p95 reduction relative to Demand and show all 16 layers to put that case in perspective.])
#graph("layers")
#cap[*Figure 3.* Tail’s p95 reduction relative to Demand by layer. The largest reduction was 13.70% at L7 and the smallest was −3.41% at L13. Negative values mean Tail was slower. The two placements tied in one layer.]
== Same tokens and time step, different destinations
Of the 256 windows in L7, the first to equal Demand’s p95 occurred at step 49 of the first batch. We applied both placements to the same 512 selections. Rows identify source ranks, columns identify destination ranks, and cells count one-way transfers.
#graph("case",w:84%)
#cap[*Figure 4.* The orange outlines mark A → B traffic at the upper right and B → A traffic at the lower left. Local assignments on the diagonal generate no network traffic. Each time above the matrix includes dispatch and combine for this window alone.]
#gap
Demand sent $29+37+20+32=118$ vectors from A to B and 97 from B to A. Tail sent 103 and 92, respectively. On the busier uplink, one-way traffic fell from 472 KiB to 412 KiB. For both placements, replay time equaled the link lower bound plus startup time.
#align(center)[$ T_"Demand" = 2 (2 + (118 times 4096)/12500) = 81.33248 "μs" $]
#align(center)[$ T_"Tail" = 2 (2 + (103 times 4096)/12500) = 71.50208 "μs" $]
#gap
#note([One window and the full distribution], [The placements differed by 9.83 μs in this window. Across all L7 windows, p95 was 81.33 μs for Demand and 70.19 μs for Tail. Changing the placement can change which window falls at the 95th percentile.])

#pagebreak()
#sec([06   /   TRADE-OFFS],[Typical latency and the cost of the tail],[The mean of the layer percentiles and the percentile of the sum answer different questions. To measure communication for a full decode step, we first sum all layer times at that step.])
== Layer and step latency in Pinned · Shared · 64
#tab(("Method","p50","Mean","p95","Step p95","Remote GiB","Cross KiB","Link μs"),data.case,(1.15fr,.73fr,.73fr,.73fr,1.04fr,1.21fr,1fr,.9fr),hi:3,sz:9pt)
#cap[*Table 5.* The first three times are per-layer statistics averaged across layers. Step p95 applies to the sum over 16 layers. All times are in μs. Remote volume totals both phases over the test set. Cross-group volume averages dispatch traffic in both directions per window. Link time is the average per-layer p95 of the longest one-way link occupancy.]
Relative to Demand, Tail reduced remote traffic by 0.78% and mean per-layer p95 by 3.82%. The p95 reduction relative to Load was 27.88%. Tail also accounts for source-specific demand, so the comparison with Load cannot isolate the contribution of the tail objective.

Compared with Trace, Tail lowered mean per-layer p95 by 0.45 μs but raised the mean of the layer medians by 0.82 μs. The p95 for an entire step was 1,064.73 μs with Trace and 1,062.77 μs with Tail. Step latency depends on whether the slowest windows in different layers coincide.
#gap
== Tail placements across all scenarios
#tab(("Policy · Fabric · B","Seed","Mean","p50","CVaR95","Remote GiB","Max KiB","Load ratio"),data.aux,(106pt,.65fr,.73fr,.7fr,.91fr,1.19fr,.9fr,1fr),sz:8.95pt,pad:5.85pt)
#cap[*Table 6.* Times are in μs. Max KiB is the p95 of the busiest one-way link’s payload per window. Load ratio is the p95 of the maximum assignment count across ranks divided by the mean count across ranks. Remote volume covers the full test set. The remaining metrics, apart from the seed, are layer averages.]
#gap
#note([What the compute-load constraint guarantees], [Of 128 Tail layer placements, none exceeded 1.10 times the Load baseline during calibration and four exceeded it on the test set. The largest test ratio occurred at L3 in Mixed · Shared · 16. For the p95 of peak assignments, the Tail-to-Load ratio was 47/41 = 1.146 on test requests and 46/42 = 1.095 on calibration requests. The constraint places no bound on GPU execution time.],alert:true)

#pagebreak()
#sec([07   /   SEARCH ABLATION],[Where do gradient updates help most?],[We compared the proposal’s gradient search with the Korean guide’s swap-only search [P]. Both used the same initial placement, 320 candidates, and the same evaluation criteria.])
#tab(("Policy · Fabric · B","Adj. RR","Swap D","Swap T","Swap C","Grad C","Swap s","Grad s"),data.swap,(106pt,1fr,1fr,1fr,1fr,1fr,.95fr,.95fr),hi:5,sz:9pt,pad:5.8pt)
#cap[*Table 7.* D denotes Demand, T denotes Trace, and C denotes Tail with CVaR95. Columns from adjusted RR through Grad C show mean per-layer p95 in μs. The last two columns give single-core CPU seconds for Tail search across three seeds and 16 layers, excluding validation and testing. Grad includes both gradient updates and swaps.]
#gap
== Search time at a fixed candidate budget
Combining gradients and swaps reduced Tail’s p95 relative to swaps alone in five of eight scenarios. The largest reduction was 7.16% in Pinned · Shared · 64. Among swap-only methods, Tail reduced p95 by 0.98–3.69% relative to Demand.

In the selected Tail runs, 64 gradient updates produced an average of 57.26 distinct integer placements per layer. On average, the load constraint ruled out 22.95 proposals and 6.01 proposals improved the best objective. Of the next 256 swaps, the search accepted 8.49 on average. Median search time across scenarios was 0.94 s for swaps alone and 1.54 s for gradients plus swaps.
#gap
== Applying the same constraints to simpler baselines
*Adjusted round-robin.* RR exceeded the load limit in 76 of 128 layer comparisons. We replaced only those layers with their Load placements. In each scenario, this affected 9 of 16 layers at B~=~16 and 10 at B~=~64. Table 4 reports the original RR results.

*Minimizing cross-group volume (Cut).* We ranked experts by the difference in demand between groups, $d_A-d_B$, and assigned the top 32 to A. Each difference measures the traffic saved by placing the expert in A. With group capacity as the only constraint, this ordering minimizes total cross-group traffic. Within each group, we applied Load. If a placement exceeded the load limit, we reversed the least beneficial exchanges first and fell back to Load if necessary.
#note([Limits of optimizing total volume], [On the shared fabric at B~=~64, Cut’s p95 was 9.56% lower than Load’s under Pinned and 4.58% higher under Mixed. With Pinned, the load constraint forced us to undo 12.12 exchanges per layer on average. Minimizing the initial traffic cut gives no guarantee about p95 after load repair.])

#pagebreak()
#sec([08   /   SENSITIVITY],[Where does the bottleneck move?],[We kept the Pinned · Shared · 64 placements fixed as we varied the uplink capacity from 6.25 to 50 GB/s per direction. This isolates the effect of bandwidth.])
#graph("links")
#cap[*Figure 5.* The left panel shows mean per-layer p95. The right panel shows the fraction of windows in which uplink occupancy time exceeded that of every send and receive port. Ties with ports do not count as uplink bottlenecks. Each port ran at 25 GB/s and message startup cost was 2 μs.]
== When rank ports become the bottleneck
At 12.5 GB/s, the uplink was the sole bottleneck in 100.00% of Load windows and 100.00% of Tail windows. At 25 GB/s, the shares were 100.00% for Load and 19.12% for Tail. At the same link speed, which resource saturates first depends on cross-group traffic and the volume each rank sends and receives.

At 50 GB/s, the shares fell to 0.00% for Load and 0.00% for Tail. The two send ports in a group can transmit at most 50 GB/s combined. The uplink therefore cannot take longer to serve their traffic than the busier send port. The p95 gap between Load and Tail shrank from 27.12 μs at 12.5 GB/s to 2.30 μs at 50 GB/s.
#gap
== How startup costs affect absolute and relative gains
#tab(("Message startup","Demand p95","Tail p95","Difference","Reduction"),(
 ("0 μs","68.94 μs","66.15 μs","2.79 μs","4.04%"),
 ("2 μs","72.94 μs","70.15 μs","2.79 μs","3.82%"),
 ("10 μs","88.94 μs","86.15 μs","2.79 μs","3.13%")
), (1.3fr,1.1fr,1fr,1fr,.95fr),hi:4,sz:9.5pt)
#cap[*Table 8.* The uplink runs at 12.5 GB/s. The difference is Demand minus Tail, and the percentage uses Demand as the denominator. With remote traffic, startup costs overlap within each phase and apply twice per round trip. The absolute difference stayed constant across all three settings.]
#gap
== Does the gap depend on the alignment of requests?
For Mixed · Uniform, we independently shifted each test request by a random offset of 0–63 steps, wrapping around at the end. We moved all its layers together. This changed which tokens coincided across requests while preserving each token’s top eight experts and each request’s mean demand.

At B~=~64, the original p95 was 40.93 μs for Demand and 40.50 μs for Tail. Across 32 random shifts, the averages were 40.62 μs and 40.35 μs. The gap narrowed from 0.44 μs to 0.27 μs. Experts selected together by a single token remained together throughout this test.

#pagebreak()
#sec([09A   /   DISTRIBUTION SHIFT],[What if the source groups switch?],[We froze the placement learned under Pinned and swapped the source groups for math and code. We then optimized a second placement for both assignments and tested it under each.])
#graph("shift",w:96%)
#cap[*Figure 6.* Shared fabric with B~=~64. Pinned-only Tail uses the original assignment for calibration. Dual-policy Tail uses both the original and reversed assignments. All experiments allow bidirectional traffic. Under Reversed, math originates at R2 and R3, and code at R0 and R1.]
== Why the source group matters
For Pinned-only Tail, p95 rose from 70.15 μs under the original assignment to 126.43 μs after reversal. The latter was 31.14% higher than Load’s 96.41 μs under reversal.

On calibration requests, the total variation distance between math and code expert selection distributions averaged 0.425 across layers. We computed this distance as half the sum of the absolute differences in each expert’s selection share. Reversing the source groups turns within-group assignments into cross-group assignments and vice versa.
#gap
== Optimizing one placement for both assignments
We augmented each calibration demand matrix with a copy whose source rows were ordered R2, R3, R0, R1. We minimized CVaR95 over the pooled costs, giving each assignment equal weight. On validation requests, we chose the seed with the smallest worst-case mean per-layer p95 across the two policies. Each candidate required twice as many windows.

At B~=~64, Dual-policy Tail achieved 95.34 μs after reversal, a 24.59% reduction relative to Pinned-only Tail. With the original assignment, it reached 95.59 μs, a 36.26% increase. At B~=~16, p95 fell by 21.17% after reversal and rose by 27.46% under the original assignment. This exploratory analysis followed the primary evaluation and used the same request splits.

After reversal, the paired 95% intervals for the reduction were 20.81–21.60% at B~=~16 and 23.68–25.36% at B~=~64. These intervals exclude uncertainty from the choice of experimental conditions.
#gap
#note([Choosing a placement for deployment], [At B~=~64, Pinned-only Tail had the lower p95 under the original policy. Taking the worse of the two policies, Dual-policy Tail reduced p95 from 126.43 μs to 95.59 μs. Both placements kept every expert in place during evaluation.])
#cap[The files `shift.csv`, `robust_search.csv`, and `robust_placements.csv` contain the reversed and mixed results, seed selection, and 32 additional layer placements, respectively.]

#pagebreak()
#sec([09B   /   DEVICE SENSITIVITY],[Does the collection device change the ranking?],[We selected placements and seeds using the RTX 5090 trace. We then substituted CPU routing decisions for the test requests, keeping request IDs, batches, source ranks, topology, and expert ownership fixed.])
== Where generation diverges on identical prompts
#tab(("Domain","All 64 tokens","Token IDs","Expert sets","Same history","Overlap"),(
  ("Math", "120 / 256", "73.48%", "66.97%", "93.08%", "7.930"),
  ("Code", "196 / 256", "89.44%", "82.03%", "92.65%", "7.925"),
  ("Overall", "316 / 512", "81.46%", "74.50%", "92.84%", "7.927"),
),(.83fr,1.06fr,.96fr,1fr,1.19fr,.83fr),sz:9.2pt,pad:6pt)
#cap[*Table 8a.* Agreement over all 512 requests. The first two metrics count fully matching generations and the fraction of positions with matching token IDs. Expert sets match if the same eight experts were selected, in any order, at a given step and layer. The last two columns give set agreement and the mean number of shared experts when token histories match through the current input token.]
One difference in token selection can affect later tokens. When the generated histories matched, the two devices chose an average of 7.93 of the same eight experts per routing decision. The overlap count distinguishes a one-expert mismatch from a larger change even when both count as a set mismatch.
#gap
== Replaying the same 256 test requests with fixed placements
#tab(("Policy · Fabric · B","Tail GPU","Tail CPU","D GPU","D CPU","T GPU","T CPU"),(
  ("Mixed · Uniform · 16", "14.16", "14.10", "+2.54", "+2.78", "-1.02", "-0.62"),
  ("Mixed · Shared · 16", "28.33", "28.29", "+2.40", "+2.40", "+0.14", "+0.29"),
  ("Mixed · Uniform · 64", "40.50", "40.45", "+1.07", "+0.70", "-0.71", "-0.82"),
  ("Mixed · Shared · 64", "94.97", "94.89", "+1.70", "+1.66", "+0.30", "+0.34"),
  ("Pinned · Uniform · 16", "13.55", "13.54", "+2.91", "+2.89", "-1.15", "-0.92"),
  ("Pinned · Shared · 16", "22.23", "22.27", "+4.07", "+3.72", "+1.99", "+1.63"),
  ("Pinned · Uniform · 64", "38.71", "38.69", "+1.46", "+1.44", "-2.52", "-2.48"),
  ("Pinned · Shared · 64", "70.15", "69.90", "+3.82", "+4.32", "+0.64", "+1.10"),
),(109pt,1fr,1fr,.85fr,.85fr,.85fr,.85fr),hi:1,sz:9pt,pad:5.8pt)
#cap[*Table 8b.* GPU and CPU identify the devices that collected the traces. The Tail columns give mean per-layer p95 on the virtual network (μs). D and T show Tail’s percentage reductions against Demand and Trace, respectively, using the same trace in each comparison. Positive values favor Tail.]
*All three methods kept the same ranking in every scenario.* The absolute difference between the two traces in Tail’s mean per-layer p95 averaged 0.068 μs. The largest change in the reduction relative to Demand was 0.50 percentage points in Pinned · Shared · 64.
#gap
#note([Scope of this comparison], [Both traces use the same prompts. This control measures sensitivity to numerical variation in routing and adds no independent requests. We kept the GPU-selected placements fixed throughout. The results describe simulated network latency. They do not measure differences in CPU and GPU inference speed.])

#pagebreak()
#sec([10   /   CONCLUSION & REPRODUCIBILITY],[Conclusions and reproducibility],[Tail reduced communication p95 relative to Demand in all eight scenarios. Trace was faster than Tail in all four uniform-fabric scenarios. Tail was faster in all four shared-fabric scenarios.])
== Implications for placement
On the shared fabric with 64 requests, reversing the source groups raised p95 for Pinned-only Tail from 70.15 μs to 126.43 μs. Dual-policy Tail reached 95.59 μs and 95.34 μs, respectively. The choice of placement depends on where requests originate and whether the priority is latency under the usual assignment or the worst case.

Lina #text(fill:teal)[[3]] studied communication bottlenecks and dynamic resource allocation in distributed MoE. GEM #text(fill:teal)[[4]] examined GPU performance differences and expert co-selection. We assigned each expert to one of four equally capable ranks without replication, isolating the effects of link contention and the optimization objective.
#gap
== Verification and limitations
#tab(("Check","Result"),(
 ("Routing","Every selection contained eight distinct IDs. All 64 experts appeared in every layer."),
 ("Placement","We checked ownership and slot counts for 1,088 layer placements. All 76 violations of the calibration load limit came from unadjusted RR."),
 ("Independent replay","An independent NumPy implementation recomputed 696,320 test windows. Its maximum absolute difference from the C++ simulator in one-way time was about 3.55 × 10⁻¹⁴ μs."),
 ("Reproduction","Excluding run times, 14 tables, 68 replay arrays, and 48 additional device comparisons matched within numerical tolerance."),
), (100pt,1fr),al:true,sz:9.1pt,pad:5pt)
#cap[*Table 9.* The window count includes repeated use of the same requests across 68 placement and scenario combinations. See `README.md` for instructions, `placements.csv` for ownership, and `audit.json` for the independent checks.]
We assumed lossless, fixed paths and omitted packet queues, transport protocols, ECN, PFC, and overlap between communication and computation. In Pinned · Uniform · 64, Tail exceeded the link lower bound in 26.98% of windows after subtracting startup costs. The mean excess over all windows was 0.154 μs. Validation on a physical fabric would require measured link rates and startup costs, along with more independent request batches.
#gap
#note([Reproduction environment], [We used Python 3.12.3, PyTorch 2.8.0+cu128, Transformers 4.55.4, NumPy 2.2.6, and SciPy 1.15.3. After installing the dependencies, run `bash scripts/reproduce.sh` to repeat the evaluation from the saved trace. Replay requires neither a GPU nor model weights.])
== References and project materials
#ref([P],"https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/b76f7188fe1525dd070821954a13483ca2da660c",[Kim, Cho & Han. Burst-Aware Expert Placement for MoE Inference. Project proposal and Korean guide, pp. 1–20.])
#ref([1],"https://arxiv.org/abs/2409.02060",[Muennighoff et al. OLMoE: Open Mixture-of-Experts Language Models. arXiv:2409.02060.])
#ref([2],"https://huggingface.co/allenai/OLMoE-1B-7B-0924/blob/6d84c48581ece794365f2b8e9cfb043c68ade9c5/config.json",[Ai2. OLMoE-1B-7B-0924, revision 6d84c485. ] + link("https://github.com/huggingface/transformers/blob/v4.55.4/src/transformers/models/olmoe/modeling_olmoe.py")[Transformers v4.55.4, OLMoE implementation.])
#ref([3],"https://www.usenix.org/conference/atc23/presentation/li-jiamin",[Li et al. Accelerating Distributed MoE Training and Inference with Lina. USENIX ATC, 2023.])
#ref([4],"https://arxiv.org/abs/2605.19945",[Wawdhane et al. GEM: GPU-Variability-Aware Expert to GPU Mapping for MoE Systems. arXiv:2605.19945.])
#ref([5],"https://arxiv.org/abs/2110.14168",[Cobbe et al. Training Verifiers to Solve Math Word Problems. GSM8K, 2021.])
#ref([6],"https://arxiv.org/abs/2108.07732",[Austin et al. Program Synthesis with Large Language Models. MBPP, 2021.])
#ref([7],"https://sites.math.washington.edu/~rtr/papers/rtr187-CVaR2.pdf",[Rockafellar & Uryasev. Conditional Value-at-Risk for General Loss Distributions. J. Banking & Finance, 2002.])
#ref([8],"https://arxiv.org/abs/1308.3432",[Bengio et al. Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation. 2013.])
