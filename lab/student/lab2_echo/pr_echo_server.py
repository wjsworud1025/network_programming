"""
[LAB 2] 첫 TCP 서버 만들기 - Echo 서버
=====================================================================
목표
  - 서버 소켓의 기본 흐름을 직접 작성합니다.
        socket() → bind() → listen() → accept() → recv()/send() → close()
  - accept() 가 '새 소켓'을 돌려준다는 점을 이해합니다.
        server_sock : 접속을 기다리기만 하는 소켓 (LISTENING)
        conn        : 접속한 클라이언트 한 명과 대화하는 소켓 (ESTABLISHED)

실행 (터미널 2개)
  터미널 A:  python echo_server.py
  터미널 B:  python echo_client.py
  터미널 C:  netstat -an | findstr 9000      (mac: netstat -an | grep 9000)

이 버전은 '한 번에 한 명'만 처리합니다. (여러 명 동시 처리는 LAB 4)
=====================================================================
"""

import socket

HOST = "127.0.0.1"
PORT = 9000
BUFFER_SIZE = 1024

class EchoServer:
    def __init__(self, host:str = HOST, port:str = PORT):
        self.host = host
        self.port = port
        self.server_sock: socket.socket | None = None

    def start(self) -> None:
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((self.host, self.port))
        print(f"[서버] {self.host}:{self.port} 에서 대기 중 (LISTENING)  Ctrl+C 로 종료")

    def handle_client(self, conn:socket.socket, addr:tuple) -> None:
        with conn:
            while True:
                data = conn.recv(BUFFER_SIZE)
                if not data:
                    break
                print(f"[수신] {addr[0]}:{addr[1]} → {data.decode('utf-8', errors='replace')!r}")
                conn.sendall(data)
        print(f"[종료] {addr[0]}:{addr[1]} 연결 끊김")

    def server_forever(self) -> None:
        self.start()
        try:
            while True:
                conn, addr = self.server_sock.accept()
                print(f"[접속] {addr[0]}:{addr[1]}  (새 소켓으로 대화 시작)")
                self.handle_client(conn, addr)
        except KeyboardInterrupt:
            print("\n[서버] 종료합니다")
        finally:
            if self.server_sock:
                self.server_sock.close()

if __name__ == "__main__":
    EchoServer().serve_forever()
