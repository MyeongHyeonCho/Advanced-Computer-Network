#let ink = rgb("142F48")
#let teal = rgb("00766D")
#let orange = rgb("B34427")
#let gray = rgb("4D6477")
#let pale = rgb("D7E3E7")
#let wash = rgb("F2F6F8")
#let mint = rgb("E8F5F0")
#let body = ("Noto Sans", "Noto Sans CJK KR", "DejaVu Sans")
#let data = json("tables.json")
#set document(title: "MoE 추론의 순간 수요를 고려한 Expert 배치", author: ("Hyeonseo Kim", "Myeonghyeon Cho", "Taejoon Han"), keywords: ("OLMoE","CVaR","Expert parallelism","All-to-all"))
#set text(font: body, size: 11.1pt, lang:"ko", fill:ink, tracking:-.12pt)
#set par(leading: .79em, spacing:1em, justify:false)
#set page(paper:"a4", margin:(x:19mm,top:22mm,bottom:20mm),
  header: context [
    #set text(size:8.2pt, fill:gray, tracking:.12pt)
    #text(weight:"bold",fill:teal)[ADVANCED COMPUTER NETWORK] #h(.6em) / #h(.6em) 고급컴퓨터네트워크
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
#show raw: it => text(font:("DejaVu Sans Mono","Noto Sans CJK KR"),size:8.5pt,fill:teal,it)
#show heading.where(level:1): it => block(above:0pt,below:9pt)[#text(size:21pt,weight:"bold",tracking:-.5pt,it.body)]
#show heading.where(level:2): it => block(above:16pt,below:8pt)[#text(size:14pt,weight:"bold",tracking:-.25pt,it.body)]
#let tag(t) = block(above:0pt,below:9pt)[#text(size:8.6pt,weight:"bold",fill:teal,tracking:.7pt,t)]
#let lead(t) = block(above:1pt,below:12pt)[#set par(leading:.6em)
  #text(fill:gray,size:11.2pt,t)]
#let cap(t) = block(above:4pt,below:10pt)[#set par(leading:.56em)
  #text(size:9.15pt,fill:gray,t)]
#let note(title,t,alert:false) = block(width:100%,inset:(x:11pt,y:9pt),above:10pt,below:9pt,
  fill:if alert {rgb("FFF3ED")} else {mint},stroke:(left:2.1pt+(if alert {orange} else {teal}) ))[
    #set par(leading:.57em,spacing:4pt)
    #text(size:10.1pt,weight:"bold",fill:if alert {orange} else {teal},title)
    #parbreak()
    #text(size:10.15pt,t)
]
#let graph(n,w:100%) = block(above:7pt,below:2pt,width:100%)[#align(center)[#image("fig/"+n+".svg",width:w)]]
#let tab(head,rows,cols,hi:-1,sz:9pt,pad:6.5pt,al:false) = block(width:100%,above:7pt,below:6pt)[
  #set par(leading:.52em)
  #set text(size:sz,tracking:-.12pt)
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
#let ref(i,url,txt) = block(above:7.5pt,below:7.5pt)[#set par(leading:.44em)
  #grid(columns:(23pt,1fr),[#text(fill:teal,weight:"bold",size:8.7pt)[#i]], [#text(size:9.1pt,link(url,txt))])]
#let sec(k,t,subtitle) = {tag(k);heading(level:1,t);lead(subtitle)}
#let gap = v(1fr)

#tag[FINAL REPORT   /   EXPERT PARALLELISM]
#block(above:7pt,below:10pt)[#text(size:24.2pt,weight:"bold",tracking:-.65pt)[MoE 추론의 순간 수요를 고려한 Expert 배치]]
#text(size:12.6pt,weight:"medium",fill:teal)[All-to-All 통신의 꼬리 지연을 줄이는 경사 기반 정적 배치]
#v(8pt)
#grid(columns:(1fr,1.15fr,1fr), gutter:10pt,
  [*Hyeonseo Kim* #h(3pt) #text(size:9pt,fill:gray)[20265514]],
  [*Myeonghyeon Cho* #h(3pt) #text(size:9pt,fill:gray)[20265375]],
  [*Taejoon Han* #h(3pt) #text(size:9pt,fill:gray)[20255648]])
#v(6pt)
#line(length:100%, stroke:1pt+ink)
== 초록
MoE(Mixture of Experts) 모델은 토큰마다 일부 신경망 블록(expert)을 골라 실행한다. 여러 토큰이 같은 시점에 특정 expert를 선택하면 같은 링크에 전송이 몰린다. 이때 통신을 늦추는 것은 전체 바이트 수보다 마지막 전송이 끝나는 시각일 수 있다. 본 연구는 OLMoE의 실제 선택 기록을 고정하고, expert의 위치를 정하는 기준이 통신 지연에 미치는 영향을 측정했다.

512개 요청에서 디코드 토큰 32,768개를 수집하고, 가상 4개 랭크에서 요청 구성·배치 크기·네트워크를 바꿔 8개 조건을 비교했다. 단계별 네트워크 비용 중 최악의 5% 평균을 줄인 *Tail* 배치는 수요를 먼저 평균한 배치보다 모든 조건에서 *레이어별 통신 p95의 평균을 0.89–3.27% 낮췄다.* 단계별 비용의 평균을 줄이는 방법까지 비교하면 결과는 망 구조에 따라 달라졌다.
#gap
== Tail로 바꿨을 때 통신 지연은 얼마나 줄었는가
#graph("effects")
#cap[*그림 1.* Tail의 통신 p95 감소율. 점은 최종 평가값, 가로선은 요청 묶음을 짝지어 재표집한 95% 구간이다. 양수는 Tail의 지연이 더 짧음을 뜻한다. 행의 숫자는 가상 배치 크기이며 ○는 균일망, □는 공유망이다.]
가장 큰 감소율은 수학과 코드 요청을 서로 다른 그룹에 배정하고, 64개 요청이 공유망을 이용할 때 관측됐다. 이때 평균 수요 기준 72.69 μs가 Tail에서 70.31 μs로 줄었다. 반면 같은 배치의 레이어 16개 중 3개에서는 p95가 더 높았다.
#gap
#note([어떤 정보를 보존해야 하는가], [단계별 비용을 계산하는 것만으로도 큰 차이가 났다. 균일망 네 조건에서는 그 비용의 평균을 줄인 배치가 가장 빨랐다. 공유망 네 조건에서는 Tail의 점추정치가 가장 낮았으나, 두 방식의 차이가 재표집 구간에서 0을 벗어난 경우는 한 조건이었다.])
#cap[*평가 범위*  실제 모델의 라우팅은 CPU에서 수집했다. 통신 시간은 유한 대역폭과 경합을 반영한 흐름 수준 모의실험 값이다. 물리 GPU 네 장에서의 응답 시간이나 처리량 개선을 뜻하지 않는다.]

#pagebreak()
#sec([01   /   WORKLOAD], [무엇을 고정하고 무엇을 바꿨는가], [라우터가 선택한 expert는 그대로 유지한다. 각 expert를 저장할 랭크만 바꾸면 동일한 계산 요청이 네트워크의 어느 경로를 이용하는지 비교할 수 있다.])
== 라우팅과 배치의 분리
MoE 모델의 라우터는 토큰마다 일부 expert를 선택한다. 입력 활성값을 가진 랭크를 *출발 랭크*, 선택된 expert를 저장한 랭크를 *소유 랭크*라 한다. 두 랭크가 다르면 활성값을 보내고(dispatch), 계산 결과를 반환받는다(combine). 추론 중 여러 출발지와 목적지가 동시에 이 교환을 수행한다.

학습된 라우터의 동작은 OLMoE #text(fill:teal)[[1, 2]]에서 얻었다. 같은 요청의 토큰이 서로 다른 데이터 분할로 흩어지지 않도록 요청 ID를 먼저 나눴다. 실제 추론의 한 묶음 안에서 각 요청은 독립된 문맥과 KV 캐시를 가진다. 가상 통신 묶음은 분할을 마친 뒤에 구성했다.
#tab(("단계","설정","관측 또는 검증 항목"),(
  ("입력","GSM8K 문장제 256건, MBPP Python 코드 256건","중복 없는 24토큰 접두부 [5, 6]"),
  ("모델","OLMoE-1B-7B-0924 · BF16 · 16개 레이어","레이어당 64개 중 top-8 선택"),
  ("생성","KV 캐시 사용, 매번 최댓값 토큰 선택","프리필 제외, 요청당 64회 디코드"),
  ("기록","요청 × 단계 × 레이어 × 선택 순서","512 × 64 × 16 × 8 = 4,194,304건"),
  ("검산","처음 두 단계에서 모델 내부 top-k를 직접 관측","131,072개 ID가 순서까지 일치"),
), (48pt,1.35fr,1fr),al:true,sz:8.9pt,pad:5.4pt)
#cap[*표 1.* MBPP에서는 질문 대신 예시 풀이 코드의 시작 부분을 사용했다. 생성 중 종료 토큰이 나온 두 요청은 모두 탐색용이었다. 고정 길이 부하를 유지하기 위해 그 뒤에도 생성했다. 출력 품질은 평가 대상에서 제외했다.]
#gap
== 탐색·검증·평가 요청은 서로 겹치지 않는다
#tab(("구분","수학","코드","전체 요청","B=16 묶음 / 윈도우","B=64 묶음 / 윈도우"),(
  ("탐색", "96","96","192","12 / 768","3 / 192"),
  ("검증", "32","32","64","4 / 256","1 / 64"),
  ("최종 평가", "128","128","256","16 / 1,024","4 / 256")
), (1fr,.65fr,.65fr,.95fr,1.65fr,1.65fr),hi:3)
#cap[*표 2.* 윈도우는 한 묶음이 디코드 한 단계에서 레이어 하나를 실행한 단위다. 표의 값은 레이어당 개수다. 영역별 순열의 난수 시드는 20261214이며 각 분할에서 수학과 코드를 번갈아 배치했다.]
*혼합* 조건에서는 모든 랭크가 수학과 코드를 절반씩 맡는다. *분리* 조건에서는 R0·R1은 수학, R2·R3은 코드를 맡는다. 각 랭크의 요청 수는 B/4로 같고 요청의 출발지는 64단계 내내 고정된다. 두 조건의 묶음 구성원과 디코드 시점은 같다.
#gap
== 수집 장비와 수치 재현성
8개 요청으로 두 단계의 파일럿을 먼저 실행했다. 본 수집은 총 184.09초, 최대 상주 메모리 19.42 GiB를 사용했다. 레이어 8의 expert 0에 합성 입력을 2·8·64행씩 넣은 CPU 시간 중앙값은 각각 179·207·610 μs였다. 예열 5회 후 30회 측정했으며 통신 시간에는 더하지 않았다.

같은 8개 요청도 수집 배치를 8에서 512로 바꾸자 처음 두 단계의 256개 선택 집합 중 5개가 달라졌다. 따라서 비교 전체에서 한 번 수집한 기록을 공유했다.
#note([제안서와 달라진 수집 장비], [서버의 RTX 5090에서 CUDA 초기화 오류 999와 장치 이탈 기록이 확인됐다. Ryzen 9 9900X의 물리 코어 12개로 동일 체크포인트의 전체 가중치를 실행했다. GPU 메모리와 GPU expert 시간은 미측정이다. 수집 배치 512는 가상 통신 배치 16·64와 독립이다.],alert:true)

#pagebreak()
#sec([02   /   NETWORK MODEL],[마지막 전송이 끝나는 시간을 계산한다],[출발지와 목적지가 같은 전송은 제외한다. 나머지는 랭크 쌍마다 한 메시지로 합치고, 경로를 공유하는 흐름에 대역폭을 재분배한다.])
#graph("topology",w:93%)
#cap[*그림 2.* 공유망에서 그룹을 건너는 메시지는 송신 포트, 방향별 업링크, 수신 포트를 사용한다. 같은 그룹의 메시지는 업링크를 거치지 않는다. 균일망에는 랭크별 송신·수신 포트 제약만 둔다. 모든 속도는 실험 시나리오 값이다.]
== 선택 기록을 메시지로 변환
한 레이어에서 $n_(t s e)$를 윈도우 $t$에 출발지 $s$가 expert $e$를 선택한 횟수, $X_(e r)$를 $e$의 소유자가 $r$일 때만 1인 변수로 둔다. BF16 활성 벡터 하나는 $2048 times 2 = 4096$ 바이트다. 원격 방향별 전송량은 다음과 같다.
#align(center)[$ D_(t s r) = 4096 dot bold(1)_(s != r) sum_e n_(t s e) X_(e r) , quad C_(t s r) = D_(t r s) . $]
같은 토큰의 여러 expert가 한 랭크에 있더라도 선택 횟수만큼 전송한다. B=16일 때는 로컬을 포함해 128회 선택, 편도 512 KiB에 해당한다. 원격 전송량은 대각선을 뺀 $D$와 $C$의 합이다. 경로상의 링크 수를 곱하지 않는다.
#gap
== 탐색용 하한과 평가용 재생 모델
*탐색.* 각 단계에서 링크 $l$을 통과하는 바이트 합을 $b_(t l)$, 초당 전송 용량을 $c_l$로 둔다. 전송과 반환 각각의 최장 링크 점유 시간을 더해 비용 $z_t$를 구한다.
#align(center)[$ z_t = max_l (b_(t l)^D / c_l) + max_l (b_(t l)^C / c_l) . $]
*평가.* 모든 비어 있지 않은 메시지가 동시에 시작하고 각각 2 μs의 시작 비용을 치른다. 각 흐름의 전송률을 똑같이 높이다가 포화된 링크의 흐름은 고정하고, 남은 흐름은 잔여 용량 안에서 계속 높인다. 이것이 max-min 공정 할당이다. 다음 완료까지의 최소 시간만큼 진행하고, 완료된 흐름을 제거한 뒤 전송률을 다시 계산한다.

마지막 dispatch가 끝나야 combine을 시작한다. 역방향 링크는 독립 자원이며 두 단계의 시간을 합산한다. 시작 비용은 한 단계 안에서 겹친다. 모든 전송이 로컬이면 그 단계의 시간은 0이다.
#gap
== 손계산으로 점검한 두 가지 경계
해설서의 두 흐름이 1 MB씩 보낼 때, 독립된 1 GB/s 링크에서는 1 ms, 하나를 공유하면 2 ms가 걸렸다. 200개 윈도우의 두 랭크 예시에서는 총 원격 전송량과 단계별 비용 평균이 같은 두 배치의 편도 p95가 12에서 10으로 줄지만 p50은 8에서 10으로 늘었다. 단위는 한 선택의 전송 시간이다.
#note([왜 링크 부하만으로 끝내지 않는가], [1 GB/s 포트에서 R0과 R2가 각각 R1에 3 kB, 다른 두 원격지에 각 1 kB를 보낸다고 하자. R1의 6 kB로 계산한 하한은 6 μs다. 두 송신 포트가 세 흐름을 지원하는 첫 3 μs에는 R1이 2 kB만 받는다. 남은 4 kB에 4 μs가 더 걸려 실제 재생값은 7 μs다. 이 검산에서는 시작 비용을 0으로 두었다.])

#pagebreak()
#sec([03   /   OPTIMIZATION],[평균을 내는 순서가 배치를 바꾼다],[한 번 평균을 낸 수요 행렬은 같은 순간에 몰린 선택을 복원할 수 없다. 수요를 집계하는 시점과 꼬리 구간에 부여하는 가중치를 분리해 비교한다.])
== 세 가지 목적함수
#tab(("기호","탐색 기준","계산 순서"),(
  ([Demand],[$z(overline(n))$],[출발지별 수요를 먼저 평균한 뒤 병목 비용을 한 번 계산한다.]),
  ([Trace],[$1/W sum_t z_t$],[각 윈도우의 병목 비용을 구한 뒤 W개를 평균한다.]),
  ([Tail],[$"CVaR"_(0.95)(z)$],[비용이 큰 순서로 정확히 상위 5%의 질량을 평균한다.])
), (65pt,96pt,1fr),al:true,sz:9.45pt)
#cap[*표 3.* 세 방법에 동일한 링크 비용과 부하 제한을 적용한다. Demand는 평균 수요, Trace는 단계별 비용 평균, Tail은 비용의 꼬리 평균을 뜻한다. 모두 레이어별로 독립 최적화한다.]
p95는 오름차순으로 정렬한 $W$개 중 $ceil(0.95W)$번째 값이다. CVaR95는 꼬리 지연의 크기까지 반영한다 #text(fill:teal)[[7]]. 예를 들어 탐색용 B=64의 192개 윈도우에서는 가장 큰 9개에 다음 값의 0.6배를 더해 9.6으로 나눈다. 경계에서 동률이면 남은 가중치를 동률 표본에 똑같이 나눈다.

배치를 고정하면 각 링크의 부하는 수요에 선형이다. 선형함수들의 최댓값은 볼록하므로 $z(overline(n)) <= overline(z(n))$이다. 윈도우마다 병목 링크가 달라지면 부등식이 엄격해질 수 있다. 평균 수요만 보면 이러한 교대가 사라진다.
#gap
== 실제 배치에 적용하는 세 가지 제약
*소유권과 용량.* 각 expert는 한 랭크에만 저장하며, 각 랭크는 레이어당 16개를 갖는다. Round-robin은 expert ID를 4로 나눈 나머지를 사용한다. Load는 선택량 순으로 expert를 꺼내 슬롯이 남은 랭크 중 누적 선택량이 가장 작은 곳에 넣는다.

*연산 부하.* 각 윈도우에서 로컬까지 포함한 랭크별 선택 수의 최댓값을 구한다. 그 p95가 같은 레이어의 Load 배치보다 10% 넘게 크면 후보를 기각한다. 이 검사는 탐색 자료에서만 수행한다.
#align(center)[$ G(X)= Q_(0.95) (max_r sum_(s,e) n_(t s e) X_(e r)) , quad G(X) <= 1.10 G(X_"Load") . $]
#gap
== 경사 갱신과 교환 탐색
*① 초기화와 투영.* Load 소유 점수는 0.30, 나머지는 0으로 시작한다. 64×4 점수 행렬에서 각 랭크 열을 16번 복제한다. 선형 할당 문제를 풀어 점수 합을 최대화하는 64개 슬롯을 채운다.

*② 경사 추정.* 순전파에서는 정수 배치의 실제 비용을 계산한다. 역전파에서는 링크 최댓값에 log-sum-exp의 미분을 쓰고, 행별 softmax에 대한 직통 추정기(STE)를 적용한다 #text(fill:teal)[[8]]. 열별 평균 경사를 빼 슬롯 총량 방향을 제거한다. 평활 온도는 4 KiB를 25 GB/s로 보내는 0.16384 μs다.

*③ 실행 가능성 복구.* Adam으로 64회 갱신한다. 학습률 0.10, 두 모멘트 계수 0.9와 0.999, 안정화 항은 $10^(-8)$이다. 부하 초과 시 최선 배치로 돌아가며 점수에 최선 배치와 기각 배치의 차이의 0.30배를 더한다. 허용된 후보 중 목적값이 가장 작은 배치를 보관한다.

*④ 교환.* 서로 다른 두 랭크에서 하나씩 골라 256회 교환을 시도한다. 제약을 지키고 목적값이 낮아질 때만 채택한다. 교환 전용 대조군은 같은 초기값에서 320회 교환한다. 기각한 후보도 예산에 포함한다.

#pagebreak()
#sec([04   /   HELD-OUT RESULTS],[8개 조건 모두에서 평균 수요 배치를 앞섰다],[평가의 기본 단위는 레이어별 dispatch와 combine의 합이다. 각 레이어에서 먼저 p95를 구한 후 16개 값에 같은 가중치를 줬다. 표의 감소율은 이 평균의 비율로 계산했다.])
#tab(("요청 · 망 · B","RR","Load","Demand","Trace","Tail","감소율","95% 구간"),data.main,(1.42fr,.7fr,.78fr,.94fr,.77fr,.77fr,.82fr,1.15fr),hi:5,sz:9.05pt,pad:5.7pt)
#cap[*표 4.* 통신 p95 평균(μs). 감소율과 구간(%)은 Demand 대비 Tail 기준이다. RR은 부하 제약 적용 전의 원형이다. 제약을 위반한 레이어만 Load로 바꾼 비교값은 표 7에 제시했다.]
#gap
== 비교 기준을 바꾸면 결론도 달라진다
8개 조건과 16개 레이어의 128개 비교에서 Tail은 Demand보다 100개에서 빨랐고, 15개에서 같았으며 13개에서 느렸다. 동일한 탐색 시드로 짝지은 24개 비교에서도 Tail의 평균 p95가 Demand보다 낮았다. 이때 감소율 범위는 0.26–4.50%였다. 시드를 바꿔도 평가 입력은 같으므로 이들을 독립된 표본으로 세지는 않았다.

Trace를 기준으로 보면 균일망에서 Tail의 평균 p95는 0.61–2.22% 높았다. 공유망에서는 0.29–1.09% 낮았다. 이 중 분리·공유·16에서의 감소율은 1.09%이고 95% 재표집 구간은 0.18–2.50%였다. 나머지 세 공유망 조건의 구간에는 0이 포함됐다.
#gap
== 원격 바이트가 늘어도 p95는 낮아질 수 있다
혼합·공유·16에서 Demand의 원격 비율은 74.93%, Tail은 75.00%였다. 반면 가장 바쁜 링크의 편도 부하 p95 평균은 154.00 KiB에서 148.25 KiB로 줄었다. 전송량의 합이 소폭 늘어도 한 방향으로 몰리는 양이 줄어들면 마지막 메시지가 더 빨리 도착할 수 있다.
#gap
== 탐색과 평가 사이의 경계
세 목적함수의 경사 및 교환 탐색에 시드 17·29·43을 썼다. 시드별 후보 예산은 같다. 시드가 같으면 교환할 랭크와 슬롯의 난수열도 같다. 검증 요청에서 레이어별 재생 p95의 평균이 가장 작은 시드를 모델 전체에 하나 선택했다. 동률은 전체 평균 지연과 시드 오름차순으로 해소했다. 시간은 소수점 열 자리까지 비교했다.
#note([재표집 단위와 불확실성], [각 묶음의 모든 단계와 레이어를 함께 뽑고, 방법 간에도 같은 묶음을 사용했다. B=16에서는 16개 묶음을 복원추출해 2,000회 반복했다. B=64에서는 4개 묶음으로 가능한 $4^4=256$개 순서 조합을 전부 계산했다. 각 반복에서 p95와 감소율을 다시 구해 2.5·97.5 백분위수를 제시했다.])
#cap[고정한 배치에 대한 조건부 구간이다. B=64의 독립 묶음은 여전히 4개이고 검증 묶음은 1개다. 재학습·새 모델·다중 비교의 불확실성을 포함하지 않으므로 모집단 전체에 대한 우월성으로 해석하기 어렵다.]

#pagebreak()
#sec([05   /   LINK CONTENTION],[분리·공유·64에서 병목을 추적하다],[평균 수요 대비 감소율이 가장 큰 조건을 골라 레이어, 윈도우, 방향별 전송량 순으로 살펴봤다. 사례 선택의 영향을 구분하기 위해 16개 레이어의 결과를 모두 표시했다.])
#graph("layers")
#cap[*그림 3.* 레이어별 Demand 대비 Tail의 p95 감소율. L7에서 12.89%로 가장 많이 줄었다. 반대로 L12에서는 6.92% 늘었다. L5의 두 배치는 같은 p95를 기록했다.]
== 같은 시각, 같은 토큰을 다른 랭크로 보낸다면
L7의 평가 윈도우 256개 중 Demand의 p95에 처음 도달한 시점은 첫 묶음의 23번째 단계였다. 이 윈도우의 expert 선택 512건을 두 배치에 각각 적용했다. 행은 출발지, 열은 목적지, 숫자는 한 방향으로 보내는 선택 건수다.
#graph("case",w:84%)
#cap[*그림 4.* 상단 오른쪽과 하단 왼쪽의 주황색 테두리 영역이 각각 A→B와 B→A다. 대각선의 로컬 계산은 통신에서 제외한다. 위 시간은 이 윈도우 한 개의 전송과 반환 합계다.]
#gap
Demand에서는 A→B가 $29+35+25+29=118$건, B→A가 106건이다. Tail에서는 각각 83건과 90건으로 바뀌어 더 바쁜 방향도 달라졌다. 이때 가장 바쁜 방향의 전송량은 472 KiB에서 360 KiB로 줄었다. 양쪽 모두 업링크가 병목이므로 아래 손계산과 재생 시간이 일치한다.
#align(center)[$ T_"Demand" = 2 (2 + (118 times 4096)/12500) = 81.33248 "μs" $]
#align(center)[$ T_"Tail" = 2 (2 + (90 times 4096)/12500) = 62.98240 "μs" $]
#gap
#note([단일 사례와 분포의 차이], [위 윈도우에서는 두 배치가 18.35 μs 차이 났다. L7 전체의 p95를 별도로 구하면 81.33 μs와 70.85 μs다. 배치가 바뀌면 95백분위에 놓이는 윈도우도 바뀌기 때문이다.])

#pagebreak()
#sec([06   /   TRADE-OFFS],[꼬리 지연과 평소의 비용을 함께 본다],[모든 레이어가 끝나는 시각을 구하려면 같은 디코드 단계의 레이어 시간을 먼저 합해야 한다. 레이어별 백분위수의 평균과 이 합의 백분위수는 서로 다른 지표다.])
== 분리·공유·64에서 지표에 따라 순위가 달라졌다
#tab(("방식","p50","평균","p95","단계 p95","원격 GiB","교차 KiB","병목 μs"),data.case,(1.17fr,.77fr,.77fr,.77fr,1.14fr,1fr,1fr,.94fr),hi:3,sz:9.05pt)
#cap[*표 5.* p50·평균·p95는 레이어 기준, 단계 p95는 16개 레이어 통신 시간 합의 p95다(μs). 원격량은 평가 전체의 왕복 합계다. 교차량은 윈도우당 그룹 간 편도 양방향의 합을 평균했다. 병목은 편도 최장 링크 점유 시간의 p95 평균이다.]
Tail은 Demand 대비 원격 전송량을 0.17% 줄였고 p95를 3.27% 줄였다. Load와 비교하면 p95가 27.53% 낮다. 후자에는 요청의 영역과 출발 그룹이 맞물려 생긴 지역성의 효과도 들어가므로 전체 차이를 꼬리 목적함수의 효과로 볼 수 없다.

Trace와 비교하면 Tail은 레이어별 p95 평균이 0.29 μs 낮지만, 중앙값은 1.11 μs 높다. 단계 통신 시간의 p95도 Trace가 1,069.32 μs, Tail이 1,072.60 μs다. 어떤 지표를 서비스의 목표로 삼는지에 따라 선택이 달라진다.
#gap
== 전체 조건에서의 Tail 배치
#tab(("요청 · 망 · B","시드","평균","p50","CVaR95","원격 GiB","최대 KiB","부하비"),data.aux,(1.52fr,.56fr,.82fr,.8fr,.98fr,1fr,1fr,.8fr),sz:9.1pt,pad:5.85pt)
#cap[*표 6.* 시간 단위는 μs다. 최대 KiB는 윈도우마다 가장 많은 데이터를 실은 단일 편도 링크의 바이트 수에서 구한 p95다. 부하비는 전체 랭크의 평균 선택 수로 최대 선택 수를 나눈 값의 p95다. 시드와 원격량을 제외한 값은 레이어 평균이다.]
#gap
#note([연산 부하 제약이 보장하는 범위], [Tail의 탐색 배치 128개는 모두 1.10배 이내였다. 최종 평가에서는 분리·공유·16의 L0 한 곳이 46/41 = 1.122배였다. 탐색 자료에서는 같은 레이어가 46/42 = 1.095배였다. 요청이 달라질 때 부하 제한을 다시 점검해야 하며, 선택 횟수만으로 GPU 실행 시간을 보장할 수 없다.],alert:true)

#pagebreak()
#sec([07   /   SEARCH ABLATION],[경사 갱신을 추가한 효과는 어디서 컸는가],[영문 제안서의 경사 기반 탐색과 한국어 해설서의 교환 전용 탐색을 각각 구현했다 [P]. 같은 초기 배치와 후보 320개를 사용하고 평가 기준을 통일했다.])
#tab(("요청 · 망 · B","RR 보정","교환 D","교환 T","교환 C","경사 C","교환 초","경사 초"),data.swap,(1.48fr,.87fr,.85fr,.85fr,.85fr,.85fr,.82fr,.82fr),hi:5,sz:9pt,pad:5.8pt)
#cap[*표 7.* D는 Demand, T는 Trace, C는 CVaR95를 사용한 Tail이다. RR 보정부터 경사 C까지는 통신 p95 평균(μs)이다. 마지막 두 열은 각 Tail 방법에서 3개 시드와 16개 레이어를 모두 탐색한 단일 코어 CPU 시간(초)이다. 검증과 최종 평가는 제외했다.]
#gap
== 같은 후보 수와 같은 실행 시간은 다르다
분리·공유에서 경사와 교환을 함께 쓴 Tail은 교환 전용 Tail보다 B=16에서 6.20%, B=64에서 6.23% 빨랐다. 혼합에서는 네 조건 모두 차이가 0.5% 미만이었다. 교환 전용끼리 비교해도 Tail은 Demand보다 평균 p95가 0.27–2.62% 낮았다.

최종 선택한 Tail 실행에서 레이어당 64회 경사 갱신 중 서로 다른 정수 배치가 평균 57.48개 나왔다. 부하 제약으로 평균 22.68개가 기각됐고, 5.88개가 최선 기록을 바꿨다. 이후 256회 교환에서 8.33개를 추가로 채택했다. 후보 수는 같아도 조건별 탐색 시간의 중앙값은 교환 0.96초, 경사와 교환 1.58초였다.
#gap
== 단순 기준도 같은 제약으로 검토했다
*RR 보정.* 순환 배치는 128개 레이어 조건 중 84개에서 부하 한도를 초과했다. 위 표에서는 해당 레이어만 Load로 교체했다. B=16에서는 16개 중 9개, B=64에서는 12개가 교체됐다. 보정 전 결과는 표 4에서 확인할 수 있다.

*그룹 간 총량 기준(Cut).* 추가 대조군으로 각 expert의 그룹별 수요 차이 $d_A-d_B$를 계산해 상위 32개를 A에 할당했다. A에 한 개를 배치할 때 절약되는 교차량이 그 차이이므로 그룹 용량만 고려하면 이 정렬이 총 교차량을 최소화한다. 각 그룹 안에서는 Load로 나눴다. 부하 제약을 넘으면 이득이 작은 교환부터 되돌리고, 끝까지 실패하면 Load를 사용했다.
#note([총량 최적화의 한계], [공유망 B=64에서 Cut은 Load 대비 분리 조건에서 11.78% 빨랐지만 혼합 조건에서는 5.50% 느렸다. 분리 조건에서도 제약 때문에 레이어당 평균 10.38쌍을 되돌렸다. 원래 정렬의 최적성은 이 제약을 적용한 뒤의 p95까지 보장하지 않는다.])

#pagebreak()
#sec([08   /   SENSITIVITY],[업링크가 빨라지면 어디가 막히는가],[분리·공유·64에서 선택한 배치를 고정하고 방향별 업링크만 6.25–50 GB/s로 바꿨다. 각 속도에서 다시 최적화하지 않았으므로 같은 배치가 망 변화에 보이는 반응을 읽을 수 있다.])
#graph("links")
#cap[*그림 5.* 왼쪽은 레이어별 p95 평균, 오른쪽은 업링크 점유 시간이 모든 송수신 포트보다 긴 윈도우 비율이다. 동률은 제외했다. 각 랭크의 포트는 25 GB/s, 메시지 시작 비용은 2 μs로 고정했다.]
== 업링크와 랭크 포트 사이의 병목 이동
업링크가 12.5 GB/s일 때 Load와 Tail의 모든 윈도우에서 업링크가 병목이었다. 25 GB/s에서는 그 비율이 Load 99.98%, Tail 25.05%로 갈렸다. Tail이 그룹 사이의 트래픽을 줄이면서 송수신 포트가 먼저 한계에 도달하는 경우가 늘었다.

50 GB/s에서는 두 방법 모두 업링크 단독 병목이 사라졌다. 한 그룹의 송신 포트 두 개가 밀어낼 수 있는 최대 합이 50 GB/s이므로 업링크 점유 시간은 두 송신 포트 중 더 바쁜 쪽의 시간을 초과할 수 없다. 이때 Load와 Tail의 p95 차이는 2.97 μs로, 12.5 GB/s에서의 26.71 μs보다 작았다.
#gap
== 시작 비용은 절대 차이와 상대 차이에 다르게 작용한다
#tab(("메시지 시작 비용","Demand p95","Tail p95","차이","감소율"),(
 ("0 μs","68.69 μs","66.31 μs","2.38 μs","3.46%"),
 ("2 μs","72.69 μs","70.31 μs","2.38 μs","3.27%"),
 ("10 μs","88.69 μs","86.31 μs","2.38 μs","2.68%")
), (1.3fr,1.1fr,1fr,1fr,.95fr),hi:4,sz:9.5pt)
#cap[*표 8.* 업링크 12.5 GB/s. 모든 윈도우의 두 단계에 원격 메시지가 있었다. 한 단계 안의 시작 비용은 서로 겹쳐 각 윈도우에 정확히 두 번 더해진다. 따라서 절대 차이는 일정하고 상대 감소율은 작아진다.]
#gap
== 시간 정렬만 바꿔도 차이가 남는가
혼합·균일 조건의 평가 요청마다 0–63단계의 독립적인 원형 이동을 적용했다. 한 요청 안에서 모든 레이어를 같이 옮겨 토큰별 top-8과 요청별 평균 수요를 보존했다. 단순히 윈도우 순서를 바꾸는 것과 달리, 동시에 실행되는 토큰의 조합이 달라진다.

B=64에서 32회 이동 후 Demand는 평균 40.85 μs, Tail은 40.26 μs였다. 원래의 41.17 μs와 40.33 μs보다 격차가 작아졌지만 순위는 유지됐다. 이 조작은 토큰 내부의 동시 선택을 보존하므로 차이 전체를 요청 간 동기화로 설명할 수 없다.

#pagebreak()
#sec([09   /   DISTRIBUTION SHIFT],[출발 그룹이 뒤바뀔 때의 정적 배치],[분리 조건에서 학습한 위치표를 고정한 채 수학과 코드의 출발 그룹을 서로 맞바꿨다. 이때 드러난 약점을 보완하고자 두 배정을 함께 고려한 후속 실험을 수행했다.])
#graph("shift",w:96%)
#cap[*그림 6.* 공유망 B=64. 원래 배정 Tail은 분리 조건만, 두 배정 Tail은 분리와 그룹 반전 조건을 함께 사용했다. 모든 실험의 네트워크는 양방향 전송을 허용한다. 그룹 반전에서는 수학이 R2·R3, 코드가 R0·R1에서 출발한다.]
== 효과와 위험은 같은 원인에서 나온다
분리 조건을 학습한 Tail은 원래 배정에서 70.31 μs로 Load보다 빨랐다. 그룹을 반전시키자 123.64 μs로 늘어 Load의 97.39 μs보다 느려졌다. 탐색 요청에서 수학과 코드의 expert 선택 분포 간 총변동거리는 레이어 평균 0.421이었다. 각 영역의 expert별 선택 비율 차이에 절댓값을 취해 더한 뒤 2로 나눈 값이다. 두 영역이 서로 다른 expert를 자주 선택하므로 출발 그룹에 맞춘 지역성은 반전 시 오히려 부담이 된다.
#gap
== 개선 실험에서 포기한 것과 얻은 것
탐색용 수요 행렬에 출발지 행을 R2·R3·R0·R1 순서로 바꾼 사본을 추가했다. 두 배정에 같은 질량을 두고 합친 비용의 CVaR95를 최소화했다. 검증 단계에서는 두 배정의 p95 평균 중 더 큰 값이 가장 작은 시드를 택했다. 전체 후보 수는 그대로지만 후보마다 확인하는 윈도우는 두 배다.

B=64에서 반전 시 p95는 123.64 μs에서 95.59 μs로 22.69% 줄었다. 반면 원래 배정에서는 70.31 μs에서 95.79 μs로 36.23% 늘었다. B=16에서도 반전 시 21.36% 줄고 원래 배정에서는 26.99% 늘었다. 이 결과는 기본 평가에서 문제를 발견한 뒤 같은 분할로 수행한 탐색적 분석이다.

반전 조건에서 기존 배치 대비 감소율의 95% 재표집 구간은 B=16에서 20.67–21.71%, B=64에서 22.49–22.94%였다. 이 범위에는 조건을 관찰한 뒤 실험을 추가한 데 따른 불확실성이 들어 있지 않다.
#gap
#note([운영 조건에 따른 선택], [요청의 출발 그룹이 안정적이고 업링크의 꼬리 지연이 중요하면 해당 분포에 맞춘 Tail을 먼저 검토한다. 두 배정 중 어느 쪽이 올지 모르고 최악의 조건을 중시한다면 양쪽을 학습한 고정 배치가 유리했다. B=64에서 두 배정 중 더 큰 p95가 123.64 μs에서 95.79 μs로 줄었다. 두 후보 모두 평가 중에는 expert를 이동하지 않았다.])
#cap[자료 위치  ·  소스 반전과 혼합은 shift.csv, 시드 선택은 robust_search.csv, 추가 배치 32개는 robust_placements.csv에서 확인할 수 있다.]

#pagebreak()
#sec([10   /   CONCLUSION & REPRODUCIBILITY],[결론과 재현 범위],[평균으로 압축할 때 잃는 동시 수요 정보는 배치 결정에 유용했다. 그 정보를 어느 정도까지 꼬리 구간에 집중할지는 네트워크와 평가 지표에 따라 달랐다.])
== 네트워크 관점의 결론
균일망에서는 단계별 비용 평균을 최소화한 Trace가 네 조건에서 가장 낮은 p95를 보였다. 공유망에서는 Tail의 p95 점추정치가 가장 낮았다. 공유망을 쓰더라도 업링크가 넉넉하거나 출발 그룹이 바뀌면 그 이득이 줄거나 사라졌다. 따라서 평균 통신량에 더해 방향별 병목 부하, 출발지의 안정성, 평가할 지연 단위를 함께 정해야 한다.

선행 연구 Lina #text(fill:teal)[[3]]는 분산 MoE의 통신 병목과 동적 자원 배정을, GEM #text(fill:teal)[[4]]은 GPU 성능 차이와 동시 선택을 다뤘다. 본 실험은 같은 처리 능력을 가정한 네 랭크에 복제 없이 expert를 배정하고, 링크 경합과 목적함수의 영향을 분리해서 비교했다.
#gap
== 검산과 한계
#tab(("검증 단계","확인 결과"),(
 ("라우팅 수집","모든 선택 집합은 서로 다른 ID 8개로 구성됐다. 각 레이어에서 64개가 모두 관측됐다."),
 ("위치표와 제약","1,088개 레이어 배치에서 소유권·슬롯 수를 확인했다. 원형 RR을 제외한 960개 모두 탐색 부하 제한을 충족했다."),
 ("독립 구현","별도 NumPy 모델로 696,320개 평가 윈도우를 재계산했다. C++ 재생기와의 편도 최대 절대 오차는 3.6 × 10⁻¹⁴ μs 이하였다."),
 ("전체 재실행","실행 시간을 제외하고 요청 분할, 결과표 14개와 재생 배열 68개가 일치했다."),
), (80pt,1fr),al:true,sz:9.1pt,pad:5pt)
#cap[*표 9.* 696,320개는 68개 배치·조건 조합에 걸쳐 같은 요청을 재사용한 합계다. 독립 표본의 수가 아니다. 재현 절차는 README.md, 위치표는 placements.csv, 독립 검산은 audit.json에 기록했다.]
모델은 무손실·고정 경로를 가정하며 패킷 큐, 전송 프로토콜, ECN·PFC, 계산과 통신의 중첩을 생략했다. 균일망의 분리·64 Tail에서는 25.22%의 윈도우가 시작 비용을 뺀 뒤에도 링크 하한을 초과했다. 평균 초과분은 0.135 μs였다. 물리망으로 일반화하려면 실제 토폴로지에서 시작 비용과 링크 속도를 측정하고 더 많은 독립 요청 묶음으로 재검증해야 한다.
#gap
#note([재현 환경], [Python 3.12.3, PyTorch 2.8.0+cpu, Transformers 4.55.4, NumPy 2.2.6, SciPy 1.15.3과 g++ 13.3을 사용했다. 저장된 라우팅 기록으로 모의실험만 재현할 때는 GPU와 모델 가중치가 필요 없다. 환경 설치 후 `bash scripts/reproduce.sh`로 전체 평가를 재실행할 수 있다.])
== 참고문헌 및 실험 근거
#ref([P],"https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/b76f7188fe1525dd070821954a13483ca2da660c",[Kim, Cho & Han. Burst-Aware Expert Placement for MoE Inference. 제안서 및 한국어 해설서 1–20쪽.])
#ref([1],"https://arxiv.org/abs/2409.02060",[Muennighoff et al. OLMoE: Open Mixture-of-Experts Language Models. arXiv:2409.02060.])
#ref([2],"https://huggingface.co/allenai/OLMoE-1B-7B-0924/blob/6d84c48581ece794365f2b8e9cfb043c68ade9c5/config.json",[Ai2. OLMoE-1B-7B-0924, revision 6d84c485. ] + link("https://github.com/huggingface/transformers/blob/v4.55.4/src/transformers/models/olmoe/modeling_olmoe.py")[Transformers v4.55.4, OLMoE implementation.])
#ref([3],"https://www.usenix.org/conference/atc23/presentation/li-jiamin",[Li et al. Accelerating Distributed MoE Training and Inference with Lina. USENIX ATC, 2023.])
#ref([4],"https://arxiv.org/abs/2605.19945",[Wawdhane et al. GEM: GPU-Variability-Aware Expert to GPU Mapping for MoE Systems. arXiv:2605.19945.])
#ref([5],"https://arxiv.org/abs/2110.14168",[Cobbe et al. Training Verifiers to Solve Math Word Problems. GSM8K, 2021.])
#ref([6],"https://arxiv.org/abs/2108.07732",[Austin et al. Program Synthesis with Large Language Models. MBPP, 2021.])
#ref([7],"https://sites.math.washington.edu/~rtr/papers/rtr187-CVaR2.pdf",[Rockafellar & Uryasev. Conditional Value-at-Risk for General Loss Distributions. J. Banking & Finance, 2002.])
#ref([8],"https://arxiv.org/abs/1308.3432",[Bengio et al. Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation. 2013.])
