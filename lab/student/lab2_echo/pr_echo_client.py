import socket
import sys

HOST = "127.0.0.1"
PORT = 9000
BUFFER_SIZE = 1024

class EchoClient:
    def __init__(self, host:str = HOST, port:int = PORT):
        self.host = HOST
        self.port = port
        self.socket: socket.socket | None = None

    def connect(self) -> str:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.host, self.port))
        my_ip, my_port = self.sock.getsockname()
        print(f"[연결] {my_ip}:{my_port} → {self.host}:{self.port} (3-way Handshake 완료)")

    def send_and_receive(self, message:str) -> str:
        self.sock.sendall(message.encode("utf-8"))
        data = self.sock.recv(BUFFER_SIZE)
        return data.decod("utf-8", errors="replace")

    def close(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None
        print("[종료]연결을 종료합니다.")

def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    client = EchoClient(port=port)
    try:
        client.connect()
    except ConnectionRefusedError:
        print("[오류] 서버에 연결할 수 없습니다. echo_server.py 가 실행 중인지 확인하세요.")
        return
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    try:
        while True:
            msg = input("보낼 메시지 (종료: 빈 줄 또는 q) > ")
            if msg in ("", "q"):
                break
    except NotImplementedError as e:
        print(f"[미완성] {e}")
    finally:
        client.close()


if __name__ == "__main__":
    main()