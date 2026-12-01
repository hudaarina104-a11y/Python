import socket
import threading
import json
from server import HOST, PORT


def send(conn, message):
    conn.sendall(
        (json.dumps(message, ensure_ascii=False) + '\n').encode('utf-8')
    )


def receive(conn):
    try:
        with conn.makefile('r', encoding='utf-8') as stream:
            for line in stream:
                msg = json.loads(line)
                kind = msg['type']

                if kind == 'position':
                    print(f"\n{msg['name']}: ({msg['x']}, {msg['y']})")

                elif kind == 'chat':
                    print(f"\n{msg['name']}: {msg['text']}")

                elif kind == 'snapshot':
                    print('\nПоточні позиції:', msg['positions'])

                elif kind == 'error':
                    print('\nПомилка:', msg['text'])

                elif kind == 'join':
                    print('\nПриєднався:', msg['name'])

                elif kind == 'leave':
                    print('\nВідключився:', msg['name'])

    except OSError:
        pass

    print('\nЗ’єднання завершено')


def main():
    name = input('Введіть ім’я: ').strip()

    with socket.create_connection((HOST, PORT)) as conn:

        send(conn, {
            'type': 'join',
            'name': name
        })

        threading.Thread(
            target=receive,
            args=(conn,),
            daemon=True
        ).start()

        print('Команди: /move x y, /quit; інший текст — чат')

        try:
            while True:
                text = input('> ')

                if text == '/quit':
                    break

                if text.split()[:1] == ['/move']:
                    try:
                        _, x, y = text.split()

                        send(conn, {
                            'type': 'position',
                            'name': name,
                            'x': float(x),
                            'y': float(y)
                        })

                    except ValueError:
                        print('Формат: /move 12.5 33.8')

                else:
                    send(conn, {
                        'type': 'chat',
                        'name': name,
                        'text': text
                    })

        except (OSError, EOFError, KeyboardInterrupt):
            pass

        finally:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


if __name__ == '__main__':
    main()