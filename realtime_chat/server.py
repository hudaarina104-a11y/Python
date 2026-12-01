import socket
import threading
import json
import math

HOST = '127.0.0.1'
PORT = 5001


class Server:
    def __init__(self):
        self.clients = {}
        self.positions = {}
        self.lock = threading.Lock()

    def send(self, conn, message):
        conn.sendall((json.dumps(message, ensure_ascii=False) + '\n').encode('utf-8'))

    def broadcast(self, message, exclude=None):
        # Викликається під lock: повідомлення не перемішуються.
        for name, conn in list(self.clients.items()):
            if name != exclude:
                try:
                    self.send(conn, message)
                except OSError:
                    try:
                        conn.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

    def handle(self, conn):
        name = None
        try:
            with conn.makefile('rb') as stream:
                for line in stream:
                    with self.lock:
                        try:
                            msg = json.loads(line.decode('utf-8'))

                            if not isinstance(msg, dict):
                                raise ValueError('Очікується JSON-об’єкт')

                            kind = msg.get('type')

                            if name is None:
                                candidate = msg.get('name')

                                if (kind != 'join'
                                        or not isinstance(candidate, str)
                                        or not candidate.strip()
                                        or candidate in self.clients):
                                    raise ValueError('Потрібне унікальне ім’я')

                                name = candidate
                                self.clients[name] = conn

                                self.send(conn, {
                                    'type': 'snapshot',
                                    'positions': self.positions
                                })

                                self.broadcast({
                                    'type': 'join',
                                    'name': name
                                }, name)

                            elif kind == 'position':
                                if msg.get('name') != name:
                                    raise ValueError('Неправильне ім’я')

                                x, y = msg.get('x'), msg.get('y')

                                if not all(
                                    type(v) in (int, float)
                                    and math.isfinite(v)
                                    for v in (x, y)
                                ):
                                    raise ValueError('Некоректні координати')

                                self.positions[name] = (x, y)

                                self.broadcast({
                                    'type': 'position',
                                    'name': name,
                                    'x': x,
                                    'y': y
                                }, name)

                            elif kind == 'chat':
                                if msg.get('name') != name:
                                    raise ValueError('Неправильне ім’я')

                                text = msg.get('text')

                                if not isinstance(text, str) or not text.strip():
                                    raise ValueError('Порожній або некоректний текст')

                                self.broadcast({
                                    'type': 'chat',
                                    'name': name,
                                    'text': text
                                }, name)

                            else:
                                raise ValueError('Невідомий тип повідомлення')

                        except (ValueError, TypeError, OverflowError) as error:
                            self.send(conn, {
                                'type': 'error',
                                'text': str(error)
                            })

        except OSError:
            pass

        finally:
            with self.lock:
                if name is not None:
                    self.clients.pop(name, None)
                    self.positions.pop(name, None)

                    self.broadcast({
                        'type': 'leave',
                        'name': name
                    })

            conn.close()

    def run(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((HOST, PORT))
            server.listen()

            print(f'Сервер: {HOST}:{PORT}')

            while True:
                conn, _ = server.accept()

                threading.Thread(
                    target=self.handle,
                    args=(conn,),
                    daemon=True
                ).start()


if __name__ == '__main__':
    Server().run()