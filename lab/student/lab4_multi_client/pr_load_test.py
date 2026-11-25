"""
[LAB 4] 동시 접속 테스트 도구
=====================================================================
클라이언트 N명이 '동시에' 접속해서 각자 메시지를 몇 번씩 보내고, 걸린 시간을 잽니다.

  python load_test.py --port 9002 --clients 5     # LAB 4 멀티 서버
  python load_test.py --port 9000 --clients 5     # LAB 2 단일 서버와 비교!

관찰 포인트
  - LAB 2 서버(9000)는 손님을 한 명씩 처리하므로 총 시간이 손님 수에 비례해 늘어납니다.
  - LAB 4 서버(9002)는 거의 동시에 끝납니다.
=====================================================================
"""

import argparse
import socket
import threading
import time

def worker(client_id:int, host:str, port:int, round:int, results:list) -> None:
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=30) as s:
            for i in range(round):
                msg = f"client - {client_id} msg - {i}".encode() #bytes 로 담아야 하니까 .encode()
                s.sendall(msg)
                echo = s.resv(1024)
                if echo != msg:
                    raise ValueError(f"응답 불일치: {echo!r}") # !r : 개발자가 확인하기 쉬운 형태로
                time.sleep(0.2) #time의 sleep을 호출
        results.append(
            (client_id, time.perf_counter() - start, "OK")
        ) # 종료시간(time.perf_counter() > 끝난 시간) - 시작시간(start > 처음 기록한 시간)
    except Exception as e:
        results.append(
            (client_id, time.perf_counter() - start, f"FALL {type(e).__name__}:{e}")
        ) # type(e)의 .__name__ 이름을 출력 

def main() -> None:
    parser = argparse.ArgumentParser(description="동시접속테스트")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9002)
    parser.add_argument("--clients", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()

    results:list = [] # :list 타입 힌트
    threads = [
        threading.Thread(
            target=worker,
            args = (i, args.host, args.port, args.rounds, results)
        ) for i in range(1, args.clients + 1)
    ]
    t0 = time.perf_counter()
    for t in threads:t.start()
    for t in threads:t.join()
    total = time.perf_counter() - t0

    for cid, elapsed, status in sorted(results):
        print(f"client - {cid:<3} {elapsed:6.2f}s {status}")
    print(f"총 {args.clients}명 X {args.rounds}회 전체 소요 {total:.2f}s")

if __name__ == "__main__":
    main()