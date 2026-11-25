"""
[LAB 3] 명령어 서버 - 우리가 정한 프로토콜로 대화하기
=====================================================================
프로토콜 (모든 메시지는 한 줄, 끝은 \\n)

  클라이언트 → 서버        서버 → 클라이언트
  ---------------------    ------------------------------------------
  HELP                     OK 사용 가능한 명령: HELP, TIME, ECHO, UPPER, CALC, QUIT
  TIME                     OK 2026-11-23 14:05:09
  ECHO 안녕                OK 안녕
  UPPER hello              OK HELLO
  CALC 3 + 5               OK 8
  QUIT                     OK BYE   (그 후 서버가 연결을 닫음)
  (그 외)                  ERR 알 수 없는 명령: ...

실행
  터미널 A: python command_server.py
  터미널 B: python command_client.py
=====================================================================
"""
import socket
from datetime import datetime
from protocol import LineReader, send_line

HOST = "127.0.0.1"
PORT = 9001

class CommandServer:
    COMMANDS = ("HELP", "TIME", "ECHO", "UPPER", "CALC", "QUIT")
    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
    def calc(self, expr:str) -> str:
        parts = expr.split()
        if len(parts) != 3:
            raise ValueError("형식: CALC 숫자 연산자 숫자  (예: CALC 3 + 5)")
        a, op, b = float(parts[0]), parts[1], float(parts[2])
        if op == "+":
            result = a + b
        elif op == "-":
            result = a - b
        elif op == "*":
            result = a * b
        elif op == "/":
            result = a / b          # b == 0 이면 ZeroDivisionError
        else:
            raise ValueError(f"지원하지 않는 연산자: {op}")
        return str(int(result)) if result == int(result) else str(round(result, 6))
    def dipatch(self, line:str) -> str:
        command, _, arg = line.strip().partition(" ")
        command = command.upper()
        if command == "HELP":
            return "OK 사용 가능한 명령: "+ ", ".join(self.COMMANDS)
        if command == "TIME":
            return "OK " + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if command == "ECHO":
            return "OK " + arg
        if command == "UPPER":
            return "OK " + arg.upper()
        if command == "CALC":
            try:
                return "OK " + self.calc(arg)
            except ZeroDivisionError:
                return "ERR 0으로 나눌 수 없습니다"
            except ValueError as e:
                return f"ERR {e}"
        if command == "QUIT":
            return "OK BYE"
        return f"ERR 알 수 없는 명령: {command}"

    def handle_client(self, conn:socket.socket, addr:tuple) -> None:
        print(f"[접속] {addr[0]}:{addr[1]}")
        with conn:
            reader = LineReader(conn)
            while True:
                line = reader.read_line()
                if line in None:
                    break
                reply = self.dispatch(line)
                print(f"{line!r:<24} → {reply!r}")
                send_line(conn, reply)
                if reply == "OK BYE":
                    break
        print(f"[종료] {addr[0]}:{addr[1]}")
    def serve_forever(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.host, self.port))
            server.listen()
            print(f"[명령어 서버] {self.host}:{self.port} 대기 중  (Ctrl+C 종료)")
            try:
                while True:
                    conn, addr = server.accept()
                    self.handle_client(conn, addr)
            except KeyboardInterrupt:
                print("\n[서버] 종료")


if __name__ == "__main__":
    CommandServer().serve_forever()
