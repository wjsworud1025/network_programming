# LAB 1~5 상세 복습: 소켓에서 다중 사용자 채팅까지

**대상:** 네트워크 프로그래밍 입문자 · **권장 시간:** 약 4시간 30분 · **준비물:** Python 3.11 이상

1. 전체 그림과 LAB 1을 읽고 HTTP 요청이 이동하는 순서를 설명합니다. (30분)
2. LAB 2에서 서버와 클라이언트의 소켓 수명과 상태를 비교합니다. (25분)
3. LAB 3에서 TCP 스트림의 메시지 경계를 복원하고 용어·확인 문제로 점검합니다. (35분)
4. LAB 4에서 스레드와 공유 상태를 학습합니다. (60분)
5. LAB 5에서 채팅 메시지의 이동과 종료를 추적합니다. (90분)

> 다이어그램은 GitHub 등 Mermaid 지원 환경에서 표시됩니다. 코드 블록과 표만 읽어도 학습할 수 있습니다.

## 프로그래밍기능사 시험과 함께 학습하기

정보처리기능사는 2026년부터 프로그래밍기능사로 개편되었습니다. 응시 연도별 기준과 확인한 범위는 [출제기준 확인](exam/출제기준_확인.md)에 정리합니다. 아래 연결은 학습 순서이며, 해당 소켓 코드가 그대로 시험에 출제된다는 뜻은 아닙니다.

| 현재 실습 | 시험 대비에 연결할 개념 | 다음 학습 |
|---|---|---|
| LAB 1: HTTP 요청 | 프로토콜, OSI 계층, IP와 TCP/UDP | [보충편 1장](exam/시험연결_학습.md#1-네트워크를-계층으로-이해하기-60분) |
| LAB 2: Echo | 실행 순서, 조건·반복, 함수와 객체 | [보충편 2장](exam/시험연결_학습.md#2-프로그래밍-기초와-실행-추적-90분) |
| LAB 3: 명령 처리 | 문자열, 자료형, 예외, 테스트 입력 | [보충편 2장](exam/시험연결_학습.md#2-프로그래밍-기초와-실행-추적-90분) |
| LAB 4: 다중 접속 | 프로세스·스레드, 공유 자원 | [보충편 4장](exam/시험연결_학습.md#4-운영체제와-정보시스템-기초-60분) |
| LAB 5: 채팅 | 클래스의 역할, 사용자·메시지 데이터 구조 | [보충편 3장](exam/시험연결_학습.md#3-데이터베이스와-sql-120분) |

**학습 순서:** 이 문서의 LAB 코드 이해 → [시험 연결 보충편](exam/시험연결_학습.md) → [창작 연습문제와 해설](exam/연습문제_해설.md). 네트워크 실습에서 다루지 않은 SQL 등은 보충편에서 별도로 시작합니다.

## 0. 세 실습을 한 장으로 보기

```mermaid
flowchart LR
    A[LAB 1: 웹 클라이언트<br/>DNS와 HTTP 요청] --> B[LAB 2: Echo 서버<br/>접속을 받아 데이터 반환]
    B --> C[LAB 3: 명령 서버<br/>메시지 경계와 규칙]
    A -. 공통 .-> D[TCP 소켓: 연결하고 바이트를 주고받는 창구]
    B -. 공통 .-> D
    C -. 공통 .-> D
```

| 비교 | LAB 1 | LAB 2 | LAB 3 |
|---|---|---|---|
| 우리가 만드는 것 | HTTP 클라이언트 | Echo 서버와 클라이언트 | 명령 서버와 클라이언트 |
| 상대 프로그램 | 웹서버 | 직접 만든 프로그램 | 직접 만든 프로그램 |
| 데이터의 의미 | HTTP 요청·응답 | 받은 바이트를 그대로 반환 | 한 줄 명령과 한 줄 응답 |
| 대표 주소·포트 | 웹서버 IP:80 또는 로컬 테스트 포트 | `127.0.0.1:9000` | `127.0.0.1:9001` |
| 핵심 질문 | 이름을 어떻게 찾아 연결할까? | 서버는 접속을 어떻게 받을까? | 메시지 하나의 끝을 어떻게 알까? |

## 1. LAB 1 — 이름에서 HTTP 응답까지

### 1-1. 통신의 계층과 주소

```text
내 프로그램                           상대 프로그램
┌────────────────────┐              ┌────────────────────┐
│ HTTP: GET / 요청   │              │ HTTP: 요청 처리    │  무엇을 요청할까?
├────────────────────┤              ├────────────────────┤
│ TCP: 연결·바이트   │◀────────────▶│ TCP: 연결·바이트   │  어떻게 전달할까?
├────────────────────┤              ├────────────────────┤
│ IP: 출발지·목적지  │◀────────────▶│ IP: 출발지·목적지  │  어느 컴퓨터일까?
└────────────────────┘              └────────────────────┘
```

- **IP 주소**는 네트워크에서 통신할 인터페이스를 식별합니다. **포트**는 해당 호스트에서 통신할 애플리케이션의 끝점을 구별합니다.
- 예를 들어 `192.0.2.10:53000 → 192.0.2.20:80`에서 `53000`은 클라이언트의 임시 포트 예시이고 `80`은 HTTP 서버 포트입니다. 값은 실행 환경에 따라 달라집니다.
- `127.0.0.1`은 현재 컴퓨터를 가리키는 IPv4 루프백 주소입니다. `0.0.0.0`으로 서버를 bind하면 사용 가능한 IPv4 인터페이스에서 접속을 받겠다는 의미이며, 클라이언트가 접속할 실제 목적지 주소로 쓰는 것은 아닙니다.
- 소켓은 운영체제가 제공하는 통신 창구입니다. 주소만을 뜻하는 것은 아니며, 연결된 TCP 통신은 양쪽 IP와 포트 등으로 구별합니다.

### 1-2. 요청 한 번의 여정

```mermaid
sequenceDiagram
    participant C as 클라이언트
    participant D as DNS 해석기
    participant S as 웹서버
    C->>D: example.com의 IPv4 주소 조회
    D-->>C: IP 주소 반환 (캐시를 사용할 수도 있음)
    C->>S: SYN
    S-->>C: SYN + ACK
    C->>S: ACK: TCP 연결 수립
    C->>S: HTTP GET 요청 바이트
    S-->>C: HTTP 응답 바이트 (여러 조각 가능)
    S-->>C: 송신 종료 표시
    Note over C,S: 종료는 방향별로 진행되며 패킷 수는 상황에 따라 달라짐
```

1. **DNS**는 이름을 주소로 해석합니다. `socket.gethostbyname(host)`는 IPv4 주소 하나를 돌려줍니다. 이미 IP를 알고 있으면 이름 조회가 필수는 아닙니다.
2. `socket.socket(socket.AF_INET, socket.SOCK_STREAM)`은 IPv4 TCP 소켓을 만듭니다. `connect((ip, port))`가 성공하면 연결 수립이 완료된 상태입니다.
3. 문자열 요청을 UTF-8 **바이트**로 바꿔 `sendall()`로 전달합니다. `recv(n)`은 최대 `n`바이트를 반환하며, 필요한 만큼 반복해 읽습니다.
4. 정상적으로 상대의 송신 방향이 종료되고 남은 데이터가 없으면 `recv()`는 `b''`을 반환합니다. timeout이나 연결 재설정은 예외로 나타날 수 있습니다.

### 1-3. HTTP 메시지 해부

```text
GET / HTTP/1.1\r\n          ← 요청 줄: 메서드 / 경로 / 버전
Host: example.com\r\n       ← 어느 호스트를 요청하는지
Connection: close\r\n       ← 응답 후 연결 종료 요청
\r\n                        ← 빈 줄: 헤더의 끝
```

응답도 `HTTP/1.0 200 OK` 같은 **상태 줄**, 헤더, 빈 줄, 본문으로 구성됩니다. `200`은 성공, `404`는 요청한 자원을 찾지 못함, `500`은 서버 내부 오류의 예입니다. HTTP 오류 응답도 TCP 연결 자체는 성공했을 수 있습니다.

`raw_http_client.py`는 `Connection: close`를 요청하고 EOF까지 읽는 학습용 예제입니다. 모든 HTTP 응답을 범용적으로 처리하는 구현은 아닙니다. HTTPS는 TCP 연결 위에 TLS 암호화가 필요하므로 443 포트에 평문 요청을 보내는 것만으로 구현되지 않습니다.

### 1-4. 소스와 연결하기

| 코드 | 역할 | 관찰할 것 |
|---|---|---|
| `resolve(host)` | 이름을 IPv4 주소로 해석 | 이름과 주소가 다른 이유 |
| `build_http_request(host, path)` | CRLF를 사용하는 요청을 `bytes`로 생성 | 빈 줄과 `Host` 헤더 |
| `sock.connect((ip, port))` | 목적지에 TCP 연결 | 연결 전후 `getsockname()`의 로컬 주소 |
| `sock.sendall(...)` | 요청 바이트를 전송 | 문자열이 아닌 `bytes` |
| `sock.recv(4096)` 반복 | 응답을 조각으로 수신 | 조각 수는 메시지나 패킷 수와 동일하지 않음 |

**직접 확인:** 터미널 A에서 `python -m http.server 8080`을 실행하고, 터미널 B에서 `cd lab/student/lab1_socket_basics` 후 `python -c "from raw_http_client import fetch; print(fetch('localhost', port=8080)[:200])"`를 실행합니다. 요청 줄과 응답 상태 줄을 찾아보세요.

## 2. LAB 2 — 연결을 기다리고 Echo 하기

### 2-1. 서버와 클라이언트의 역할

```mermaid
sequenceDiagram
    participant S as 서버
    participant C as 클라이언트
    S->>S: socket → bind → listen
    C->>C: socket
    C->>S: connect
    S->>S: accept → 연결 소켓 생성
    C->>S: sendall("hello")
    S->>S: recv: 받은 바이트 확인
    S-->>C: sendall: 그대로 반환
    C->>C: recv → close
    S->>S: recv가 b'' 반환 → 연결 소켓 close
```

| 서버 API | 의미 | 비유 |
|---|---|---|
| `socket()` | 통신에 쓸 소켓 생성 | 전화를 준비 |
| `bind((host, port))` | 로컬 주소와 포트 지정 | 대표번호 배정 |
| `listen()` | 접속 요청을 기다리는 상태로 전환 | 전화 수신 준비 |
| `accept()` | 대기 중인 접속을 받아 새 연결 소켓과 상대 주소 반환 | 전화를 받아 대화 연결 |
| `recv()` / `sendall()` | 연결된 상대와 바이트 교환 | 상대의 말을 듣고 답하기 |
| `close()` | 해당 소켓의 자원 정리 | 통화 또는 접수 창구 종료 |

### 2-2. 소켓은 하나가 아니다

```text
서버 프로세스
┌──────────────────────────────────────────────────────────┐
│ 리스닝 소켓 127.0.0.1:9000 ── accept() ──┐              │
│     새 접속을 기다림                       ▼              │
│                        연결 소켓: 서버 9000 ↔ 클라이언트 53000 │
│                        이 연결의 데이터 송수신 담당       │
└──────────────────────────────────────────────────────────┘
```

리스닝 소켓은 계속 접속을 받는 역할이고, `accept()`가 돌려준 연결 소켓은 특정 클라이언트와 대화합니다. LAB 2는 `handle_client()`가 끝나야 다음 `accept()`를 호출하는 **순차 처리**입니다. 두 번째 연결이 대기열에 들어가더라도 첫 연결이 끝나기 전에는 응답하지 않을 수 있습니다. 동시 처리는 LAB 4에서 다룹니다.

### 2-3. 연결 상태 읽기

```mermaid
flowchart LR
    A[LISTENING<br/>서버가 접속 대기] -->|연결 수립| B[ESTABLISHED<br/>양쪽 통신 중]
    B -->|정상 종료 시작| C[종료 진행]
    C --> D[TIME_WAIT<br/>일반적으로 적극 종료한 쪽에서 잠시 대기]
    D --> E[상태 정리]
```

`TIME_WAIT`은 정상 종료 과정에서 나타날 수 있는 상태이며 반드시 서버나 클라이언트 중 특정 쪽에만 나타나는 것은 아닙니다. 다음 명령을 접속 전·중·후에 비교하세요.

```powershell
netstat -an | findstr 9000
```

macOS/Linux에서는 `netstat -an | grep 9000`을 사용할 수 있습니다. 출력 형식과 상태 지속 시간은 운영체제와 상황에 따라 달라집니다. 서버가 실행 중인 호스트에서만 봤는지, 같은 PC의 양 끝을 보고 있는지도 구분하세요.

### 2-4. Echo에서 알아둘 한계

LAB 2 클라이언트는 `sendall()` 후 `recv(1024)`를 **한 번** 호출하므로 짧은 실습 메시지를 보여주기 위한 코드입니다. TCP에서는 한 번 보낸 메시지가 한 번의 `recv()`로 온다고 보장하지 않습니다. 긴 메시지나 조각난 응답을 안전하게 구분하려면 LAB 3의 프레이밍 규칙이 필요합니다.

## 3. LAB 3 — TCP 스트림과 메시지 규칙

### 3-1. 전송 횟수와 수신 횟수는 다르다

```text
보낸 쪽:  sendall(b"HELLO\n")   sendall(b"TIME\n")
바이트 흐름:  H E L L O \n T I M E \n
받는 예 A:   [ HEL ] [ LO\nTIME\n ]       ← 한 메시지가 나뉨
받는 예 B:   [ HELLO\nTIME\n ]             ← 두 메시지가 합쳐짐

읽는 규칙:   \n을 찾을 때까지 버퍼에 쌓고, 첫 줄만 꺼낸다.
```

TCP는 순서 있는 바이트 스트림을 제공합니다. 애플리케이션이 호출한 `sendall()`의 경계를 보존하지 않습니다. `recv(n)`의 `n`은 **최대 크기**이지 반드시 채워 받는 크기가 아닙니다.

### 3-2. 줄바꿈 프레이밍과 버퍼

```mermaid
flowchart TD
    A[read_line 호출] --> B{버퍼에 줄바꿈이 있는가?}
    B -- 아니오 --> C[recv로 바이트를 받음]
    C --> D{b 빈 값인가?}
    D -- 예 --> E[None: 상대 송신 종료]
    D -- 아니오 --> F[버퍼에 추가]
    F --> B
    B -- 예 --> G[첫 줄과 나머지 분리]
    G --> H[첫 줄을 UTF-8로 디코딩해 반환]
    H --> I[나머지는 다음 호출을 위해 보관]
```

예를 들어 버퍼에 `b'HELP\nTIME\n'`이 들어오면 첫 호출은 `HELP`를 반환하고 `b'TIME\n'`을 남깁니다. 다음 호출은 새 `recv()` 없이 `TIME`을 반환할 수 있습니다. 제공된 `LineReader`는 연결이 끝났을 때 줄바꿈이 없는 마지막 조각을 버리고 `None`을 반환합니다. `send_line()`은 본문 속 줄바꿈을 공백으로 바꿉니다.

### 3-3. UTF-8: 글자 수와 바이트 수

```text
문자열 str:       "안녕"       ← 사람이 다루는 텍스트, 2글자
                         encode("utf-8") ↓
바이트 bytes:     EC 95 88 EB 85 95  ← 실제 전송되는 6바이트
                         decode("utf-8") ↑
```

UTF-8은 문자에 따라 바이트 수가 다릅니다. 한 글자의 바이트가 여러 `recv()`에 나뉠 수 있으므로 바이트를 모아 완성된 메시지 단위로 디코딩합니다. 예제는 `errors="replace"`를 사용해 잘못된 UTF-8을 대체 문자로 표시합니다.

### 3-4. 다른 방법: 길이 헤더

```text
┌───────────────────────────┬────────────────────────────┐
│ 4바이트 길이 헤더          │ 본문: 정확히 길이만큼 바이트 │
│ 00 00 00 06               │ EC 95 88 EB 85 95         │
└───────────────────────────┴────────────────────────────┘
          길이 = 6                 UTF-8 "안녕"
```

`struct.Struct("!I")`는 네트워크 바이트 순서(빅엔디안)의 4바이트 부호 없는 정수입니다. `send_msg()`는 UTF-8 **본문 바이트 수**를 헤더에 넣습니다. `recv_msg()`는 `recv_exact()`로 헤더 4바이트와 지정된 길이의 본문을 각각 반복 수신합니다. 실무에서는 신뢰할 수 없는 상대가 비정상적으로 큰 길이를 보낼 수 있으므로 최대 길이와 timeout도 정해야 합니다.

| 방식 | 장점 | 주의점 |
|---|---|---|
| 줄바꿈 구분자 | 읽고 시험하기 쉽다 | 본문 줄바꿈 처리와 최대 줄 길이 필요 |
| 길이 헤더 | 본문에 줄바꿈을 포함할 수 있다 | 헤더 해석, 정확한 수신, 최대 크기 검증 필요 |

### 3-5. 명령 서버의 처리 경로

```mermaid
flowchart LR
    A[클라이언트: CALC 10 / 4] --> B[send_line: UTF-8 + 줄바꿈]
    B --> C[LineReader: 한 줄 복원]
    C --> D[dispatch: 명령 분리]
    D --> E[calc: 연산자 확인 후 계산]
    E --> F[OK 2.5 + 줄바꿈]
    F --> G[클라이언트가 한 줄 읽기]
```

| 요청 | 응답 예 | 의미 |
|---|---|---|
| `ECHO 안녕` | `OK 안녕` | 인자를 그대로 반환 |
| `CALC 10 / 4` | `OK 2.5` | 허용된 연산 수행 |
| `CALC 1 / 0` | `ERR 0으로 나눌 수 없습니다` | 입력 오류를 응답으로 전달 |
| `QUIT` | `OK BYE` | 응답 후 해당 연결 종료 |

서버가 받은 문자열을 `eval()`로 실행하면 임의 코드가 실행될 수 있습니다. 예제처럼 숫자와 허용된 연산자를 따로 검증하고 처리합니다.

## 4. 용어집 — 비교하면서 기억하기

| 용어 | 뜻 | 실습 속 예 |
|---|---|---|
| DNS | 도메인 이름을 주소 등으로 해석하는 체계 | `gethostbyname()` |
| IP 주소 / 포트 | 호스트의 네트워크 주소 / 통신 끝점 구분 번호 | `127.0.0.1:9000` |
| 임시 포트 | 클라이언트 연결 등에 OS가 자동 할당하는 로컬 포트 | `getsockname()`으로 확인 |
| 소켓 | 프로그램이 네트워크 통신을 수행하는 OS 인터페이스 | `socket.socket(...)` |
| TCP | 연결을 수립하고 순서 있는 바이트 스트림을 전달하는 전송 프로토콜 | `SOCK_STREAM` |
| 3-way handshake | TCP 연결 수립을 위한 SYN, SYN+ACK, ACK 교환 | `connect()` 과정 |
| 리스닝 / 연결 소켓 | 새 접속을 기다리는 소켓 / 한 상대와 통신하는 소켓 | `listen()` / `accept()` 결과 |
| blocking / timeout | 작업 완료까지 기다림 / 기다리는 시간 제한 | `accept()`, `recv()` / `settimeout()` |
| `sendall` / `recv` | 바이트를 모두 보내도록 시도 / 최대 지정 크기만큼 수신 | `sendall(data)`, `recv(1024)` |
| EOF / `b''` | 상대 송신 종료 후 더 읽을 바이트가 없는 상태 | `recv()` 종료 조건 |
| 프로토콜 | 참여자들이 따르는 메시지 형식과 처리 규칙 | `CALC` 요청과 `OK`·`ERR` 응답 |
| 프레이밍 / 구분자 | 스트림에서 메시지 경계를 정하는 방법 / 그 경계 표시 | 줄바꿈 `\n` |
| 버퍼 | 처리하기 전 바이트를 임시 보관하는 공간 | `LineReader.buffer` |
| 인코딩 / 디코딩 | 문자열을 바이트로 변환 / 바이트를 문자열로 변환 | UTF-8 `encode()` / `decode()` |
| 헤더 / 본문 | 메시지 처리에 필요한 정보 / 실제 데이터 | HTTP 헤더 또는 4바이트 길이 + 본문 |
| `LISTENING` / `ESTABLISHED` | 접속 대기 / 연결 수립 상태 | `netstat` 결과 |
| `TIME_WAIT` | 연결 종료 후 일정 시간 유지되는 TCP 상태 | 종료 후 `netstat` 관찰 |

## 5. 오류를 위치별로 좁히기

```mermaid
flowchart TD
    A[요청 실패] --> B{이름을 IP로 해석했나?}
    B -- 아니오 --> C[DNS 이름과 네트워크 확인]
    B -- 예 --> D{TCP 연결 성공?}
    D -- 아니오 --> E[주소, 포트, 서버 실행, 방화벽 확인]
    D -- 예 --> F{응답 메시지 수신?}
    F -- 아니오 --> G[timeout, 서버 로그, 메시지 경계 확인]
    F -- 예 --> H[HTTP 상태 또는 OK / ERR 내용 확인]
```

| 증상 | 위치와 가능한 원인 | 다음 확인 |
|---|---|---|
| `socket.gaierror` | 이름 해석 실패 | 호스트 이름과 DNS 확인 |
| `ConnectionRefusedError` | 해당 주소·포트에서 연결이 거부됨 | 서버 실행 여부와 포트 확인 |
| `socket.timeout` | 설정한 시간 안에 작업이 완료되지 않음 | 목적지, 방화벽, 서버 대기 상태 확인 |
| `recv()`가 `b''` | 상대 송신 종료 후 남은 데이터 없음 | 정상 종료인지 프로토콜 중간 종료인지 확인 |
| 연결은 됐지만 응답이 안 옴 | 서버가 다른 클라이언트를 처리 중이거나 메시지 끝을 기다림 | 서버 로그와 줄바꿈 확인 |
| `ERR ...` 또는 HTTP `404` | 애플리케이션이 오류 응답을 보냄 | 요청 형식과 자원 경로 확인 |

## 6. 스스로 확인하기

1. DNS 조회와 TCP 연결 중 어느 단계가 먼저인가요? 이미 IP를 알면 무엇이 달라지나요?
2. 리스닝 소켓과 `accept()`가 반환하는 연결 소켓의 역할은 무엇인가요?
3. `recv(1024)`가 언제나 1024바이트 또는 메시지 한 개를 돌려주지 않는 이유는 무엇인가요?
4. 버퍼에 `b'ONE\nTWO\n'`이 있으면 `LineReader.read_line()`을 두 번 호출했을 때 각각 무엇을 반환하나요?
5. `"안녕"`의 UTF-8 길이 헤더에 2가 아니라 6을 넣는 이유는 무엇인가요?

<details>
<summary>답 확인</summary>

1. 이름을 쓸 때는 해석 후 주소로 연결합니다. IP를 이미 알면 이름 해석을 생략할 수 있습니다.
2. 리스닝 소켓은 접속을 기다리고, 연결 소켓은 받아들인 상대와 데이터를 주고받습니다.
3. TCP는 경계 없는 바이트 스트림이며 1024는 한 호출이 반환할 수 있는 최대 크기이기 때문입니다.
4. 첫 호출은 `ONE`, 두 번째는 남겨 둔 버퍼에서 `TWO`를 반환합니다.
5. 길이 헤더는 글자 수가 아니라 전송할 UTF-8 바이트 수를 나타내기 때문입니다.
</details>

## 실습 파일로 돌아가기

- [LAB 1 안내](lab1_socket_basics/LAB.md) · [HTTP 클라이언트](lab1_socket_basics/raw_http_client.py)
- [LAB 2 안내](lab2_echo/LAB.md) · [Echo 서버](lab2_echo/echo_server.py) · [Echo 클라이언트](lab2_echo/echo_client.py)
- [LAB 3 안내](lab3_protocol/LAB.md) · [프로토콜 구현](lab3_protocol/protocol.py) · [명령 서버](lab3_protocol/command_server.py)

---

# 7. 코드를 읽기 전에: 파이썬과 네트워크 기초

아래 코드는 원본의 핵심 실행문을 발췌하고 설명 주석을 추가한 것입니다. 원본 파일의 출력문과 예외 처리도 함께 읽어 보세요.

- **함수** `def f(x):`는 이름 붙인 작업입니다. `x`는 매개변수, `return`은 호출한 곳에 결과를 돌려줍니다. `None`은 값이 없다는 표시입니다.
- **클래스**는 데이터와 동작을 묶는 설계도입니다. `EchoServer()`는 객체를 만들고 `__init__`은 초기 상태를 설정합니다. 메서드는 클래스 안의 함수이며 `self`는 현재 객체를 가리킵니다.
- **타입 표기** `host: str`, `-> str`, `socket.socket | None`은 입력·반환값의 예상 형태를 알립니다. 표기 자체가 값을 검사하거나 변환하지는 않습니다.
- **흐름 제어** `if`는 조건 선택, `while`과 `for`는 반복, `break`는 반복 종료를 뜻합니다. `try/except/finally`는 예외 처리와 정리를 표현합니다.
- **자원 관리** `with`는 블록을 벗어날 때 소켓을 닫거나 Lock을 해제합니다. `if __name__ == "__main__":` 아래는 파일을 직접 실행할 때 실행됩니다.

서버는 요청을 기다리는 프로그램이고 클라이언트는 연결과 요청을 시작합니다. 프로토콜은 둘이 따르는 메시지 형식과 순서입니다. IP는 네트워크 주소, 포트는 호스트의 통신 종점을 구분합니다. 소켓은 운영체제가 제공하는 통신 인터페이스입니다. TCP는 순서가 유지되는 바이트 스트림을 제공하지만 송신 호출과 수신 호출의 횟수를 맞춰 주지는 않습니다.

# 8. LAB 1: 코드와 HTTP 요청 (30분)

원본: [네트워크 정보](lab1_socket_basics/my_network_info.py), [HTTP 클라이언트](lab1_socket_basics/raw_http_client.py), [실습 안내](lab1_socket_basics/LAB.md).

## 8-1. 내 네트워크 정보

`get_hostname()`은 `socket.gethostname()`으로 컴퓨터 이름을 반환합니다. `get_local_ip()`는 다음과 같이 운영체제가 목적지에 대해 선택하는 로컬 주소를 확인합니다.

```python
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:  # IPv4 UDP 소켓 생성, 종료 시 닫기
    s.connect(("8.8.8.8", 80))  # 목적지와 경로 선택; 이 호출만으로 패킷을 보내지 않음
    return s.getsockname()[0]    # 로컬 (IP, 포트)에서 IP만 반환
```

바깥의 `except OSError`는 경로 선택 등의 오류가 나면 `127.0.0.1`을 반환합니다. 이 방법은 실제 인터넷 접속 성공을 검사하지 않습니다. `is_private_ip(ip)`는 `split(".")`으로 주소를 나누고 `map(int, ...)`로 숫자로 바꿔 첫 두 부분을 RFC 1918 대역과 비교합니다. 유효한 IPv4 입력을 가정하는 교육용 함수입니다. `main()`은 각 함수를 호출하고 결과를 출력합니다.

## 8-2. 요청 생성과 송수신

`resolve(host)`의 `socket.gethostbyname(host)`는 IPv4 주소 하나를 구합니다. `build_http_request(host, path)`는 다음 요청을 만든 뒤 UTF-8 바이트로 바꿉니다.

```python
request = (
    f"GET {path} HTTP/1.1\r\n"       # 요청 방법, 경로, HTTP 버전
    f"Host: {host}\r\n"             # 요청 대상 호스트
    "User-Agent: python-socket-lab/1.0\r\n"  # 클라이언트 식별 정보
    "Connection: close\r\n"         # 응답 후 연결 종료 요청
    "\r\n"                           # 빈 줄은 헤더의 끝
)
return request.encode("utf-8")       # 문자열을 전송 가능한 바이트로 변환
```

`fetch(host, path, port)`의 주요 실행 순서는 다음과 같습니다. `show_socket_info(sock)`는 `getsockname()`과 `getpeername()`으로 양쪽 주소를 출력합니다.

```python
ip = resolve(host)                                    # 이름을 IPv4로 해석
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:  # IPv4 TCP 소켓
    sock.settimeout(5)                                # 소켓 작업의 대기 시간 제한
    sock.connect((ip, port))                          # TCP 연결 성립
    show_socket_info(sock)                            # 로컬과 상대 주소 출력
    request = build_http_request(host, path)          # HTTP 요청 바이트 생성
    sock.sendall(request)                             # 요청 전체 전송 시도
    chunks = []                                       # 수신 조각을 저장할 리스트
    while True:
        data = sock.recv(BUFFER_SIZE)                 # 최대 4096바이트 수신
        if not data:                                  # b''이면 상대 송신 종료
            break
        chunks.append(data)                           # 도착 순서대로 보관
return b"".join(chunks).decode("utf-8", errors="replace")  # 합쳐서 문자열로 변환
```

`main()`은 명령행의 호스트를 선택하고 오류를 출력합니다. `partition("\r\n\r\n")`은 첫 빈 줄을 기준으로 헤더와 본문을 나눕니다. 이 예제는 HTTPS/TLS나 HTTP 전체 규격을 구현하지 않으며 바이너리 또는 다른 인코딩의 응답을 정확히 표시하지 못할 수 있습니다.

# 9. LAB 2: 서버와 클라이언트 코드 (30분)

원본: [서버](lab2_echo/echo_server.py), [클라이언트](lab2_echo/echo_client.py), [실습 안내](lab2_echo/LAB.md).

## 9-1. `EchoServer`

`__init__`은 주소와 포트를 저장하고 `server_sock`을 `None`으로 초기화합니다. `start()`는 접속을 받을 준비를 합니다.

```python
self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # TCP 소켓 생성
self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # 주소 재사용 요청
self.server_sock.bind((self.host, self.port))   # 로컬 주소와 포트 연결
self.server_sock.listen()                      # 접속을 기다리는 상태로 전환
```

`SO_REUSEADDR`의 정확한 동작은 운영체제에 따라 다릅니다. `serve_forever()`는 다음 두 줄을 반복합니다.

```python
conn, addr = self.server_sock.accept()  # 접속을 기다린 후 연결 소켓과 상대 주소 반환
self.handle_client(conn, addr)          # 이 연결이 끝나야 다음 accept로 돌아감
```

`handle_client()`는 `with conn:`으로 연결을 관리하고 다음을 반복합니다.

```python
data = conn.recv(BUFFER_SIZE)  # 최대 1024바이트 읽기; 없으면 기다림
if not data:                   # b''이면 상대의 송신 종료
    break                      # 이 연결 처리 종료
print(data.decode("utf-8", errors="replace"))  # 표시를 위해 문자열로 변환
conn.sendall(data)             # 받은 원래 바이트를 그대로 반환
```

실제 출력문에는 상대 주소도 포함됩니다. 표시용 디코딩 결과가 깨져도 되돌려 보내는 `data` 자체는 바뀌지 않습니다. `serve_forever()`의 `finally`는 종료 시 리스닝 소켓을 닫습니다.

## 9-2. `EchoClient`

`__init__`은 목적지와 소켓 상태를 저장합니다. `connect()`는 TCP 소켓을 만들고 서버에 연결한 뒤 `getsockname()`으로 자신의 임시 포트를 확인합니다. `send_and_receive(message)`는 아래를 실행합니다.

```python
self.sock.sendall(message.encode("utf-8"))  # 문자열을 바이트로 바꿔 전송
data = self.sock.recv(BUFFER_SIZE)           # 응답 조각을 한 번 수신
return data.decode("utf-8", errors="replace")  # 표시용 문자열 반환
```

`close()`는 소켓을 닫고 참조를 `None`으로 바꿉니다. `main()`은 포트 인자를 읽고 `input()`으로 메시지를 받아 전송하며 `finally`에서 닫습니다. `recv`를 한 번만 호출하기 때문에 긴 응답이나 분할된 응답을 완전히 읽는 예제가 아닙니다. LAB 3에서 경계를 정해 해결합니다.

**실행:** `lab/student/lab2_echo`에서 서버를 먼저, 다른 터미널에서 클라이언트를 실행하고 `hello`를 입력하세요. `[응답] hello`를 확인합니다.

# 10. LAB 3: 메시지 경계와 명령 처리 (50분)

원본: [프로토콜](lab3_protocol/protocol.py), [명령 서버](lab3_protocol/command_server.py), [명령 클라이언트](lab3_protocol/command_client.py), [스트림 관찰](lab3_protocol/stream_demo.py), [안내](lab3_protocol/LAB.md).

## 10-1. `send_line`과 `LineReader`

`send_line(sock, text)`는 한 메시지를 한 줄로 만듭니다. 본문의 줄바꿈은 구분자로 오인되지 않도록 공백으로 바꿉니다.

```python
clean = text.replace("\n", " ")          # 본문의 줄바꿈을 공백으로 변경
sock.sendall((clean + "\n").encode(ENCODING))  # 끝 표시를 붙여 UTF-8로 전송
```

`LineReader`는 연결별로 남은 바이트를 보관하는 객체입니다. `__init__`은 소켓, 수신 최대 크기와 빈 버퍼를 저장합니다. 같은 연결에서는 객체를 재사용해야 남은 줄을 잃지 않습니다.

```python
while b"\n" not in self.buffer:        # 완성된 줄이 아직 없다면
    data = self.sock.recv(self.bufsize) # 소켓에서 최대 bufsize 바이트 읽기
    if not data:                        # 상대 송신 종료라면
        return None                     # 미완성 마지막 줄을 버리고 종료 표시
    self.buffer += data                 # 조각을 기존 버퍼 뒤에 추가
line, self.buffer = self.buffer.split(b"\n", 1)  # 첫 줄만 꺼내고 나머지 보존
return line.decode(ENCODING, errors="replace").rstrip("\r")  # 디코딩 후 끝의 CR 제거
```

한 번에 `b'A\nB\n'`이 오면 첫 호출은 `A`, 다음 호출은 남겨 둔 `B`를 반환합니다. 이 구현에는 최대 줄 길이 제한이 없어 신뢰하지 않는 입력에서는 버퍼가 커질 수 있습니다.

## 10-2. 길이 헤더와 명령 서버

```python
HEADER = struct.Struct("!I")                # 네트워크 순서의 4바이트 부호 없는 정수
body = text.encode(ENCODING)                # 실제 전송할 본문 바이트
sock.sendall(HEADER.pack(len(body)) + body)  # 바이트 길이 헤더와 본문을 전송
```

`send_msg()`의 핵심입니다. `recv_exact(sock, n)`은 `buf = b""`로 시작해 `len(buf) < n` 동안 `recv(n - len(buf))`를 반복합니다. 중간에 끊기면 `None`, 완성되면 바이트를 반환합니다. `recv_msg()`는 헤더 4바이트를 읽고 `HEADER.unpack(header)`로 길이를 구한 다음 그 길이만큼 읽어 디코딩합니다. 실제 서비스에서는 길이 상한과 시간 제한이 필요합니다.

`CommandServer.calc(expr)`는 `split()`한 세 항목을 확인하고 양쪽을 `float`로 바꾼 뒤 허용된 `+`, `-`, `*`, `/`를 선택합니다. 형식 오류는 `ValueError`, 0으로 나누기는 `ZeroDivisionError`입니다. 입력을 `eval()`로 실행하지 않아 임의 코드 실행을 피합니다. `dispatch(line)`은 다음 분리 후 명령에 따라 `OK` 또는 `ERR`를 반환합니다.

```python
command, _, arg = line.strip().partition(" ")  # 첫 공백으로 명령과 인자 분리
command = command.upper()                       # 명령을 대문자로 통일
```

`handle_client()`는 `LineReader`로 읽기 → `dispatch()` → `send_line()`을 반복하고 `QUIT` 응답 또는 연결 종료 시 나갑니다. `serve_forever()`는 LAB 2처럼 연결을 순차 처리합니다. `CommandClient.connect()`는 연결과 `LineReader`를 만들고 `request()`는 한 줄을 보내고 한 줄을 읽습니다. `close()`는 소켓을 닫습니다. `stream_demo.py`의 `server`, `client`, `run`은 송신과 수신 횟수를 비교합니다. 메시지가 합쳐질 수 있지만 항상 합쳐지는 것은 아닙니다.

**실행:** 명령 서버와 클라이언트를 실행하고 `ECHO 안녕`, `CALC 10 / 4`, `CALC 1 / 0`, `QUIT`을 입력해 각각 `OK 안녕`, `OK 2.5`, 오류 응답, `OK BYE`를 확인하세요.

# 11. LAB 4: 동시 접속과 스레드 (60분)

원본: [스레드 서버](lab4_multi_client/threaded_echo_server.py), [부하 테스트](lab4_multi_client/load_test.py), [실습 안내](lab4_multi_client/LAB.md).

## 11-1. 왜 스레드가 필요한가?

LAB 2는 A의 `handle_client()`가 끝나야 다음 접속을 처리합니다. B가 운영체제 대기열에 연결되더라도 A가 종료하기 전에는 응답 처리가 지연될 수 있습니다. 스레드는 한 프로세스 안의 독립적인 실행 흐름입니다. LAB 4는 메인 스레드가 새 연결을 받고 클라이언트별 작업 스레드가 대화합니다. 소켓 대기 시간을 겹쳐 사용할 수 있지만 모든 CPU 계산이 자동으로 병렬화된다는 뜻은 아닙니다.

```text
메인: accept(A) → A 스레드 시작 → accept(B) → B 스레드 시작 → 다시 accept
A:                 recv 대기 → echo → 종료
B:                                      recv 대기 → echo → 종료
```

## 11-2. `ThreadedEchoServer`와 공유 상태

`__init__`은 주소, 포트, 소켓, 접속자 수 `active`, `threading.Lock()`과 `running`을 저장합니다. 여러 스레드가 같은 객체의 값을 동시에 바꾸면 갱신이 엇갈릴 수 있습니다. Lock은 보호 구역을 한 번에 한 스레드만 실행하게 합니다.

```python
with self.lock:                 # Lock 획득; 블록 종료 시 해제
    self.active += delta        # +1 또는 -1을 공유 카운터에 반영
    return self.active          # 변경된 값을 반환
```

`_change_active(delta)`의 밑줄은 내부적으로 쓰는 메서드라는 관례입니다. `start()`는 LAB 2의 준비 과정 뒤 `server_sock.settimeout(1.0)`을 설정하고 `running = True`로 바꿉니다. 이 제한은 1초마다 `accept()`에서 돌아와 종료를 처리하기 위한 것이며, 클라이언트의 유휴 제한과 별개입니다.

## 11-3. 연결별 처리와 스레드 생성

`handle_client(conn, addr)`는 현재 스레드 이름을 얻고 접속 수를 1 증가시킵니다. `conn.settimeout(IDLE_TIMEOUT)`은 이 소켓 작업에 60초 제한을 둡니다. `recv` → 빈 바이트 확인 → `sendall` 반복은 LAB 2와 같습니다. `socket.timeout`은 대기 시간 초과, `ConnectionResetError`는 연결 리셋을 기록합니다. `finally`는 소켓을 닫고 접속 수를 감소시킵니다. 원본은 `with conn`과 `finally`에서 모두 닫는데, 이미 닫힌 소켓을 다시 닫아도 됩니다.

```python
conn, addr = self.server_sock.accept()  # 새 연결을 받음; timeout이면 다음 반복
t = threading.Thread(                   # 아직 실행하지 않은 스레드 객체 생성
    target=self.handle_client,          # 스레드에서 실행할 메서드
    args=(conn, addr),                  # 메서드에 넘길 인자 튜플
    daemon=True,                        # 비데몬 스레드가 끝나면 함께 종료될 수 있음
)
t.start()                               # 새 스레드 시작; 메인은 다음 접속 대기
```

`serve_forever()`는 `KeyboardInterrupt`를 처리하고 `finally`에서 리스닝 소켓을 닫습니다. 데몬 스레드는 프로세스 종료 때 갑자기 끝날 수 있으므로 중요한 데이터 저장이 필요한 서비스에는 별도의 정상 종료 설계가 필요합니다.

## 11-4. `load_test.py`의 측정법

`worker(client_id, host, port, rounds, results)`는 `time.perf_counter()`로 시작 시간을 기록하고 `create_connection(..., timeout=30)`으로 접속합니다. 각 반복에서 메시지를 바이트로 만들어 `sendall`, `recv`, 응답 비교, `time.sleep(0.2)`를 수행합니다. 성공 또는 예외를 (번호, 경과 시간, 상태)로 `results`에 추가합니다. 이 도구도 응답을 `recv` 한 번만 읽으므로 TCP 분할 시 정상 서버에서도 불일치가 날 수 있습니다.

`main()`의 `argparse`는 `--host`, `--port`, `--clients`, `--rounds`를 읽습니다. 리스트 내포로 클라이언트별 `Thread(target=worker, args=(...))`를 만들고, 첫 `for`에서 모두 `start()`, 두 번째 `for`에서 모두 `join()`하여 완료를 기다립니다. 전체 경과 시간을 출력합니다.

**비교 실습:** 포트 9000에서 LAB 2 서버, 포트 9002에서 LAB 4 서버를 실행하세요. 다른 터미널의 `lab4_multi_client` 폴더에서 `python load_test.py --port 9000 --clients 5`와 `python load_test.py --port 9002 --clients 5`를 차례로 실행해 총 시간을 비교합니다. 타임아웃과 실행 환경이 결과에 영향을 줄 수 있습니다.

# 12. LAB 5: 여러 사람이 대화하는 채팅 (90분)

원본: [채팅 서버](lab5_chat/chat_server.py), [채팅 클라이언트](lab5_chat/chat_client.py), [프로토콜](lab5_chat/protocol.py), [실습 안내](lab5_chat/LAB.md).

## 12-1. 메시지는 어디로 가는가?

```text
A 입력 → A 클라이언트 send_line → 서버의 A 담당 스레드 read_line
       → 서버 broadcast → 각 연결에 send_line → 각 클라이언트 수신 스레드 출력
```

여기서 broadcast는 서버가 **각 TCP 연결에 개별 전송**하는 응용 프로그램 기능입니다. IP 또는 UDP 브로드캐스트와 다릅니다. 일반 채팅은 보낸 사람을 포함한 등록된 모든 사람에게 보냅니다. `/list` 응답은 요청자에게만 보내고 `/quit`은 해당 연결을 끝냅니다.

## 12-2. 서버의 공유 자료와 메서드

`ChatServer.__init__()`의 `clients`는 `{연결 소켓: 닉네임}` 딕셔너리이고 `lock`은 딕셔너리를 여러 스레드로부터 보호합니다. `register(conn, nickname)`은 Lock 안에서 중복 확인과 등록을 함께 수행합니다. 두 작업 사이에 다른 스레드가 같은 이름을 등록하지 못하도록 하기 위해서입니다. `remove(conn)`은 `pop(conn, None)`으로 삭제한 이름 또는 `None`을 돌려주고, `nicknames()`는 이름을 정렬해 반환합니다.

```python
print(text)                         # 서버에도 메시지 기록
with self.lock:                     # 딕셔너리 복사 중 변경 방지
    targets = list(self.clients)    # 현재 연결 목록의 스냅샷 생성
for conn in targets:                # Lock을 해제한 뒤 각 연결에 전송
    if conn is exclude:             # 제외할 소켓이면
        continue
    try:
        send_line(conn, text)       # 줄바꿈 프레이밍을 사용해 전송
    except OSError:
        self.remove(conn)           # 실패한 소켓을 목록에서 제거
```

이것이 `broadcast(text, exclude=None)`의 핵심입니다. 전송은 지연될 수 있어 딕셔너리 Lock을 잡은 채 보내지 않습니다. 복사 직후 상대가 끊길 수도 있으므로 실패 처리가 필요합니다. 현재 구현은 서로 다른 스레드의 같은 소켓에 대한 전송을 별도로 직렬화하지 않고 느린 수신자의 전송 시간도 제한하지 않습니다. 실제 서비스에서는 연결별 송신 큐나 Lock, 제한 시간 등을 설계해야 합니다.

## 12-3. 서버가 한 사람을 처리하는 순서

`handle_client(conn, addr)`는 연결당 하나의 스레드에서 실행됩니다.

```python
reader = LineReader(conn)                       # 미처리 바이트를 보관할 읽기 객체
nickname = None                                 # 아직 등록되지 않은 상태
while nickname is None:                         # 등록될 때까지 반복
    send_line(conn, "NICK? 닉네임을 입력하세요") # 입력 요청 전송
    name = reader.read_line()                   # 완성된 한 줄을 읽기
    if name is None:                            # 상대가 연결을 종료했다면
        return                                  # finally를 거쳐 처리 종료
    name = name.strip()[:20]                    # 양끝 공백 제거 후 최대 20문자
    if not name or name.startswith("/"):       # 빈 이름과 명령처럼 보이는 이름 금지
        send_line(conn, "ERR 닉네임은 비울 수 없고 / 로 시작할 수 없습니다")
    elif not self.register(conn, name):          # 중복 검사를 포함한 등록 시도
        send_line(conn, f"ERR '{name}' 은(는) 이미 사용 중인 닉네임입니다")
    else:
        nickname = name                         # 성공하면 반복 종료
```

이후 환영 메시지를 본인에게 보내고 입장을 전체에 알립니다. 대화 반복에서 `read_line()`이 `None`이거나 입력을 `strip()`한 결과가 `/quit`이면 종료, `/list`이면 `nicknames()` 결과를 요청자에게만 전송, 공백이 아닌 나머지는 `[닉네임] 메시지`로 전체 전송합니다. `except (ConnectionResetError, OSError)`는 연결 오류를 처리합니다. `finally`는 목록에서 제거하고 소켓을 닫은 뒤 등록된 사람이었다면 퇴장을 알립니다. `broadcast`가 이미 제거한 연결은 `remove()`가 `None`을 반환할 수 있습니다.

`serve_forever()`는 `0.0.0.0:9003`에 bind해 사용 가능한 IPv4 인터페이스에서 요청을 받습니다. 클라이언트는 `0.0.0.0`이 아닌 서버의 실제 IP를 목적지로 사용합니다. `get_local_ip()`는 LAB 1처럼 운영체제가 선택한 로컬 IP를 보여주지만 다중 네트워크 환경에서는 상대가 접근할 수 있는 주소와 다를 수 있습니다. `accept()`마다 `Thread(..., daemon=True).start()`로 담당자를 만듭니다.

## 12-4. 클라이언트의 송신·수신 분리

`ChatClient.__init__()`은 주소와 소켓을 저장하고 `threading.Event()`를 만듭니다. Event는 스레드끼리 공유할 수 있는 상태 표시기입니다. `connect()`는 5초 제한으로 연결한 뒤 `settimeout(None)`으로 소켓 대기 제한을 없애고 `connected.set()`으로 연결 상태를 켭니다.

```python
reader = LineReader(self.sock)               # 수신 스레드의 버퍼
while self.connected.is_set():               # 연결 표시가 켜져 있는 동안
    line = reader.read_line()                # 서버 메시지 한 줄을 기다림
    if line is None:                         # 서버가 송신을 종료하면
        break
    print(f"\\r{line}\\n> ", end="", flush=True)  # 메시지와 입력 프롬프트 출력
```

`receive_loop()`는 위 작업을 수행하고 `finally`에서 `connected.clear()`를 호출합니다. 출력은 입력 중인 글자와 섞일 수 있습니다. 서버가 끊겨도 메인 스레드의 `input()`이 바로 깨어나지는 않으므로 Enter를 눌러 종료합니다.

`run()`은 `threading.Thread(target=self.receive_loop, daemon=True).start()`로 수신 담당을 시작합니다. 메인 스레드는 `input()`으로 입력을 받아 연결 상태를 다시 확인한 후 `send_line()`으로 보내고 `/quit`이면 반복을 끝냅니다. `finally`는 Event를 끄고 소켓을 닫습니다. `main()`은 명령행 서버 IP를 읽고 연결 실패를 안내합니다. LAB 5의 `protocol.py`는 LAB 3과 같은 줄 단위 송수신 도구이며, `LineReader`는 연결별로 재사용합니다.

## 12-5. 직접 실행하고 확인하기

1. `lab/student/lab5_chat`에서 `python chat_server.py`를 실행합니다.
2. 같은 폴더의 다른 터미널 두 개에서 각각 `python chat_client.py`를 실행합니다. 다른 PC라면 서버의 접근 가능한 IP를 인자로 사용합니다.
3. 각 창에 서로 다른 닉네임을 입력하고 한쪽에서 `안녕하세요`를 보내 두 창에 표시되는지 확인합니다.
4. `/list`가 요청한 창에만 표시되는지 확인하고, 한 창에 `/quit`을 입력해 다른 창의 퇴장 알림을 확인합니다.
5. 같은 닉네임을 다시 시도하고 오류 후 다른 닉네임으로 등록합니다. 실습 후 서버 터미널에서 Ctrl+C로 종료합니다.

# 13. 전체 흐름을 스스로 설명하기

1. HTTP 요청에서 이름 조회, TCP 연결, 요청 전송, 응답 읽기는 어떤 순서인가요?
2. 리스닝 소켓과 `accept()`가 반환한 연결 소켓은 각각 무엇을 하나요?
3. `sendall()`과 `recv()` 횟수가 일치하지 않을 때 `LineReader`는 남은 바이트를 어떻게 보존하나요?
4. LAB 4의 접속자 수 변경과 LAB 5의 닉네임 확인·등록을 Lock으로 감싸는 이유는 무엇인가요?
5. LAB 5에서 `input()`이 기다리는 동안에도 다른 사람의 메시지가 표시되는 이유는 무엇인가요?

<details>
<summary>답과 확인 기준</summary>

1. 이름을 IP로 해석하고 TCP 연결을 성립시킨 후 HTTP 요청을 전송하고 응답을 읽습니다.
2. 리스닝 소켓은 새로운 접속을 기다리고, 연결 소켓은 해당 클라이언트와 데이터를 주고받습니다.
3. `\\n`까지 바이트를 모아 첫 줄만 꺼내고 나머지를 인스턴스 버퍼에 저장합니다.
4. 공유 상태를 여러 스레드가 동시에 변경하거나 닉네임 확인과 등록이 엇갈리는 경쟁 조건을 막기 위해서입니다.
5. 메인 스레드가 입력을 기다리는 동안 별도 수신 스레드가 `read_line()`을 호출하기 때문입니다.
</details>
