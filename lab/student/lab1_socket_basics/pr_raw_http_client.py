"""
[LAB 1] 소켓으로 직접 HTTP 요청 보내기
=====================================================================
목표
  - requests.post() / requests.get() 한 줄 뒤에서 실제로 일어나는 일을
    socket 모듈로 하나씩 직접 실행해 봅니다.
  - 순서:  ① DNS 조회  →  ② TCP 연결(3-way Handshake)  →  ③ HTTP 요청 전송
           →  ④ 응답 수신  →  ⑤ 연결 종료(4-way)

실행
  python raw_http_client.py                 # 기본: example.com
  python raw_http_client.py neverssl.com    # 다른 HTTP(80) 사이트

배울 함수
  socket.gethostbyname(host)        도메인 → IP (DNS)
  socket.socket(AF_INET, SOCK_STREAM)  IPv4 + TCP 소켓 생성
  sock.connect((ip, port))          서버에 연결 (이 순간 SYN → SYN+ACK → ACK)
  sock.sendall(bytes)               데이터 전부 보내기
  sock.recv(n)                      최대 n바이트 받기. b'' 이면 상대가 연결 종료
  sock.getsockname() / getpeername()  내 쪽 / 상대 쪽 (IP, 포트)
=====================================================================
"""

import socket
import sys
HTTP_PORT = 80
BUFFER_SIZE = 4096

def  resolve(host:str) -> str:
    return socket.gethostname(host)

def build_http_reqeust(host:str, path:str = "/") -> bytes:
    reqeust =(
        f"GET {path} HTTP/1.1\r\n"
        f"HOST: {host}\r\n"
        "User-Agent: python-socket-lab/1.0\r\n"
        "Connection: close\r\n"
        "\r\n"
    )
    return reqeust.encode("utf-8")

def show_socket_info(sock:socket.socket) -> None:
    local_ip, local_port = sock.getsockname()
    remote_ip, remote_port = sock.getpeername()
    print(f"Local: {local_ip}:{local_port}")
    print(f"Foreign: {remote_ip}:{remote_port}")