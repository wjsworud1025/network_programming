"""
[LAB 3] 나만의 메시지 규칙(프로토콜) 만들기
=====================================================================
왜 필요한가?
  TCP 는 '스트림(물줄기)' 입니다. 보낸 횟수와 받는 횟수가 같지 않습니다.
      send("안녕")  send("하세요")      →  recv() 한 번에  "안녕하세요"  가 올 수도,
                                            "안" / "녕하세요" 로 나뉘어 올 수도 있습니다.
  그래서 '메시지가 어디서 끝나는지' 표시하는 규칙을 우리가 정해야 합니다.

방법 1) 구분자 방식 : 메시지 끝에 줄바꿈 \\n 을 붙인다.            → send_line / LineReader
방법 2) 길이 헤더   : 앞 4바이트에 본문 길이를 적고 그만큼 읽는다.   → send_msg / recv_msg

이 파일은 command_server.py / command_client.py 가 import 해서 사용합니다.
=====================================================================
"""
import socket
import struct

ECODING = "utf-8"
HEADER = struct.Struct("!I")

# S1. \n 구분자
def send_line(sock:socket.socket, text:str) -> None:
    clean = text.replace("\n"," ")
    sock.sendall((clean + "\n").encode(ECODING))

class LineReader:
    def __init__(self, sock:socket.socket, bufsize:int = 1024):
        self.sock = sock
        self.bufsize = bufsize
        self.buffer = b""
    def read_line(self) -> str | None:
        while b"\n" not in self.buffer:
            data = self.sock.recv(self.bufsize)
            if not data:
                return None
            self.buffer += data
        line, self.buffer = self.buffer.split(b"\n", 1)
        return line.decode(ECODING, error="replace").rstrip("\r")
# S2. 길이 헤더
def send_msg(sock:socket.socket, text:str) -> None:
    body = text.encode(ECODING)
    sock.sendall(HEADER.pack(len(body))+body)
def recv_exact(sock:socket.socket, n:int) -> bytes | None:
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n-len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf
def recv_msg(sock:socket.socket) -> str | None:
    header = recv_exact(sock, HEADER.size)
    if header is None:
        return None
    (length, )=HEADER.unpack(header)
    body = recv_exact(sock, length)
    if body is None:
        return None
    return body.decode(ECODING, errors="replace")