import socket

def get_hostname() -> str:
    return socket.gethostname()

def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"

def is_private_ip(ip:str) -> bool:
    a,b,*_=map(int, ip.split("."))
    return a == 10 or (
        a == 172 and 16 <= b <=31
        ) or(
            a == 192 and b ==168
        )

def main() -> None:
    try:
        host = get_hostname()
        ip = get_local_ip()
        private = is_private_ip(ip)
    except NotImplementedError as e:
        print(f"[미완성] {e}를 완성하세요")
        return
    print(f"컴퓨터 이름 : {host}")
    print(f"localhost : 127.0.0.1(나 자신. 랜카드 밖으로 나가지 않음)")
    kind = "루프백(인터넷 연결 없음)" if ip.startswith("127.") else (
            "사설(Private) IP" if private else "공인(Public) IP"
            )
    print(f"내 IP           : {ip}  ({kind})")
    print(f"소켓 예시       : {ip}:9000  = IP + 포트")
    print("\n→ ipconfig(Windows) / ifconfig(mac) 결과와 비교해 보세요.")

if __name__ == "__main__":
    main()