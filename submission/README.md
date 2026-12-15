# 제출 자료

**[최종 제출본 다운로드 · ACN_MoE_Final.zip](ACN_MoE_Final.zip?raw=true)**

이 파일에는 [한국어 보고서](../report/ACN_MoE_Report_KO.pdf)와 [영문 보고서](../report/ACN_MoE_Report_EN.pdf), [제안서와 해설서](../proposal/), [p50 비교표](../results/p50_comparison.csv)를 포함한 전체 실험 결과, 입력 자료, 코드와 테스트가 들어 있다. 압축을 풀고 `ACN_MoE_Project/README.md`를 열면 재현 절차를 볼 수 있다.

## 무결성 확인

저장소에서 내려받은 ZIP의 해시는 [SHA256SUMS](SHA256SUMS)에 있다. 압축을 해제한 뒤 `ACN_MoE_Project/`에서 다음 명령으로 각 파일을 확인할 수 있다.

```bash
sha256sum -c SHA256SUMS
```

## 이전 버전

| 실험 단계 | 원본 ZIP | 당시 저장소 |
| --- | --- | --- |
| RTX 5090 실측과 한국어 보고서 완성 | [GPU 한국어판](archive/ACN_MoE_GPU_KO_8f69351.zip?raw=true) | [`8f69351`](https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/8f69351d9ec05da76fc7482d6864edf4fbeeab05) |
| CPU 기준 실험 | [CPU 초기판](archive/ACN_MoE_CPU_3922a0c.zip?raw=true) | [`3922a0c`](https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/3922a0cefb39f1cc5ac31b5a94059df8ad838259) |

[패키징 스크립트](../scripts/package.py)가 생성하는 `ACN_MoE_Project.zip`은 실험 재현용이다. 최종 제출본에는 제안서와 해설서도 포함했다.
