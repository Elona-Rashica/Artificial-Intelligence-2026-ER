
White to move

| Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |
|:-:|:--|--:|--:|:-:|--:|:--|
| 1 | MiniMax | 9 | 0.4 | Qxd5 | +9.65 | 1. Qxd5 |
| 1 | Alpha-Beta | 9 | 0.4 | Qxd5 | +9.65 | 1. Qxd5 |
| 1 | Alpha-Beta + ordering | 9 | 0.4 | Qxd5 | +9.65 | 1. Qxd5 |
| 2 | MiniMax | 214 | 8.7 | Qxd5 | +9.53 | 1. Qxd5 Kh7 |
| 2 | Alpha-Beta | 52 | 2.3 | Qxd5 | +9.53 | 1. Qxd5 Kh7 |
| 2 | Alpha-Beta + ordering | 34 | 1.6 | Qxd5 | +9.53 | 1. Qxd5 Kh7 |
| 3 | MiniMax | 4,547 | 188.7 | Qxd5 | +10.18 | 1. Qxd5 f6 2. Kf3 |
| 3 | Alpha-Beta | 343 | 14.8 | Qxd5 | +10.18 | 1. Qxd5 f6 2. Kf3 |
| 3 | Alpha-Beta + ordering | 258 | 13.6 | Qxd5 | +10.18 | 1. Qxd5 f6 2. Kf3 |
| 4 | MiniMax | 109,986 | 7,079.3 | Qxd5 | +9.87 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| 4 | Alpha-Beta | 1,901 | 327.8 | Qxd5 | +9.87 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| 4 | Alpha-Beta + ordering | 793 | 76.0 | Qxd5 | +9.87 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| 5 | MiniMax | 2,372,297 | 134,980.6 | Qxd5 | +11.03 | 1. Qxd5 Kf8 2. Qf3 f5 3. Qxf5+ |
| 5 | Alpha-Beta | 14,514 | 865.7 | Qxd5 | +11.03 | 1. Qxd5 Kf8 2. Qf3 f5 3. Qxf5+ |
| 5 | Alpha-Beta + ordering | 6,962 | 386.8 | Qxd5 | +11.03 | 1. Qxd5 Kf8 2. Qf3 f5 3. Qxf5+ |
| 6 | Alpha-Beta | 90,702 | 4,152.0 | Qxd5 | +10.03 | 1. Qxd5 Kf8 2. Qe5 Kg8 3. Kf3 g5 |
| 6 | Alpha-Beta + ordering | 17,336 | 987.6 | Qxd5 | +10.03 | 1. Qxd5 Kf8 2. Kf3 Kg8 3. Qe5 g5 |

Black to move

| Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |
|:-:|:--|--:|--:|:-:|--:|:--|
| 1 | MiniMax | 29 | 1.5 | Qxf3+ | -9.56 | 1... Qxf3+ |
| 1 | Alpha-Beta | 29 | 1.7 | Qxf3+ | -9.56 | 1... Qxf3+ |
| 1 | Alpha-Beta + ordering | 29 | 1.7 | Qxf3+ | -9.56 | 1... Qxf3+ |
| 2 | MiniMax | 508 | 32.6 | Qg5+ | +0.29 | 1... Qg5+ 2. Kf1 |
| 2 | Alpha-Beta | 250 | 13.9 | Qg5+ | +0.29 | 1... Qg5+ 2. Kf1 |
| 2 | Alpha-Beta + ordering | 119 | 5.6 | Qg5+ | +0.29 | 1... Qg5+ 2. Kf1 |
| 3 | MiniMax | 12,720 | 602.3 | Qxd4 | -2.54 | 1... Qxd4 2. Kh2 Qxf2+ |
| 3 | Alpha-Beta | 3,258 | 145.4 | Qxd4 | -2.54 | 1... Qxd4 2. Kh2 Qxf2+ |
| 3 | Alpha-Beta + ordering | 1,277 | 56.4 | Qxd4 | -2.54 | 1... Qxd4 2. Kh2 Qxf2+ |
| 4 | MiniMax | 289,748 | 12,035.4 | Qxd4 | -0.77 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| 4 | Alpha-Beta | 12,000 | 621.9 | Qxd4 | -0.77 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| 4 | Alpha-Beta + ordering | 4,545 | 246.3 | Qxd4 | -0.77 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| 5 | MiniMax | 6,930,048 | 378,771.8 | Qxd4 | -2.48 | 1... Qxd4 2. Qc6 Qb2 3. Kf3 Qxf2+ |
| 5 | Alpha-Beta | 204,957 | 8,762.7 | Qxd4 | -2.48 | 1... Qxd4 2. Qc6 Qb2 3. Kf3 Qxf2+ |
| 5 | Alpha-Beta + ordering | 37,289 | 1,680.6 | Qxd4 | -2.48 | 1... Qxd4 2. Qc6 Qd2 3. Kf3 Qxf2+ |
| 6 | Alpha-Beta | 1,056,735 | 45,462.5 | Qxd4 | -0.91 | 1... Qxd4 2. Kg1 Qd2 3. Kh2 Qd6+ 4. Qf4 |
| 6 | Alpha-Beta + ordering | 107,041 | 5,452.0 | Qxd4 | -0.91 | 1... Qxd4 2. Kg1 Qd2 3. Kh2 Qd6+ 4. Qf4 |
