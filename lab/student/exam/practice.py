"""시험 연결 교재의 학습용 실행 예제. Python 3.11+, 외부 패키지 불필요.

실행: python -X utf8 lab/student/exam/practice.py
메모리 DB만 사용하며 네트워크 요청이나 파일 변경은 하지 않는다.
"""
import sqlite3


def count_errors(replies: list[str]) -> int:
    """ERR로 시작하는 응답 수를 반환한다."""
    count = 0
    for reply in replies:
        if reply.startswith("ERR"):
            count += 1
    return count


class ClientInfo:
    """닉네임과 보낸 메시지 수를 객체별로 보관한다."""

    def __init__(self, nickname: str):
        self.nickname = nickname
        self.sent = 0

    def record(self) -> int:
        self.sent += 1
        return self.sent


def normalize_nickname(text: str) -> str:
    """양끝 공백을 제거하고 1~20자, /로 시작하지 않는 이름만 허용한다."""
    name = text.strip()
    if not name or len(name) > 20 or name.startswith("/"):
        raise ValueError("닉네임은 1~20자이며 /로 시작할 수 없습니다")
    return name


def main() -> None:
    replies = ["OK", "ERR timeout", "OK BYE", "ERR input"]
    assert count_errors(replies) == 2
    assert count_errors([]) == 0
    assert count_errors(["OK", "error"]) == 0
    print("오류 응답 수:", count_errors(replies))

    a, b = ClientInfo("민수"), ClientInfo("지수")
    assert a.record() == 1
    assert a.record() == 2
    assert (a.sent, b.sent) == (2, 0)
    print("객체별 메시지 수:", a.sent, b.sent)

    assert normalize_nickname("  민수  ") == "민수"
    assert normalize_nickname("가" * 20) == "가" * 20
    for invalid in ["", "   ", "/quit", "가" * 21]:
        try:
            normalize_nickname(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"거부해야 할 닉네임: {invalid!r}")

    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                nickname TEXT NOT NULL UNIQUE
            );
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                body TEXT NOT NULL
            );
            INSERT INTO users VALUES (1, '민수'), (2, '지수'), (3, '하늘');
            INSERT INTO messages VALUES
                (1, 1, '안녕'), (2, 1, 'TCP 복습'), (3, 2, 'SQL 연습');
        """)
        selected = conn.execute(
            "SELECT nickname FROM users WHERE id >= 2 ORDER BY id"
        ).fetchall()
        assert selected == [("지수",), ("하늘",)]

        joined = conn.execute("""
            SELECT u.nickname, m.body
            FROM users AS u
            JOIN messages AS m ON m.user_id = u.id
            ORDER BY m.id
        """).fetchall()
        assert joined == [("민수", "안녕"), ("민수", "TCP 복습"), ("지수", "SQL 연습")]
        print("JOIN 결과:", joined)

        counts_sql = """
            SELECT u.nickname, COUNT(m.id) AS message_count
            FROM users AS u
            LEFT JOIN messages AS m ON m.user_id = u.id
            GROUP BY u.id, u.nickname
        """
        counts = conn.execute(counts_sql + " ORDER BY u.id").fetchall()
        assert counts == [("민수", 2), ("지수", 1), ("하늘", 0)]
        print("사용자별 메시지 수:", counts)
        active = conn.execute(
            counts_sql + " HAVING COUNT(m.id) >= 2 ORDER BY u.id"
        ).fetchall()
        assert active == [("민수", 2)]

        no_messages = conn.execute("""
            SELECT u.nickname FROM users AS u
            LEFT JOIN messages AS m ON m.user_id = u.id
            WHERE m.id IS NULL ORDER BY u.id
        """).fetchall()
        assert no_messages == [("하늘",)]

        # 값을 SQL 문장에 이어 붙이지 않고 매개변수로 전달한다.
        conn.execute("UPDATE users SET nickname = ? WHERE id = ?", ("민수2", 1))
        conn.rollback()
        assert conn.execute("SELECT nickname FROM users WHERE id = 1").fetchone() == ("민수",)

        # 잘못된 작성자 ID가 실제로 외래키 제약에 걸리는지 확인한다.
        try:
            conn.execute("INSERT INTO messages VALUES (?, ?, ?)", (4, 99, "실패"))
        except sqlite3.IntegrityError:
            conn.rollback()
        else:
            raise AssertionError("외래키 제약이 적용되지 않았습니다")
    finally:
        conn.close()
    print("검증 완료: 오류 집계·객체 상태·닉네임 경계·SQL 결과·제약조건")


if __name__ == "__main__":
    main()
