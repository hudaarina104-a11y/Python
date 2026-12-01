import socket
import threading
import json
import pytest
from server import Server


@pytest.fixture
def peers():
    server = Server()
    sockets, threads, streams = [], [], []

    def connect(name):
        client, remote = socket.socketpair()
        client.settimeout(2)

        worker = threading.Thread(
            target=server.handle,
            args=(remote,),
            daemon=True
        )

        worker.start()

        stream = client.makefile('rb')

        sockets.append(client)
        streams.append(stream)
        threads.append(worker)

        send(client, type='join', name=name)

        assert read(stream)['type'] == 'snapshot'

        return client, stream

    yield server, connect

    for conn in sockets:
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    for stream in streams:
        stream.close()

    for conn in sockets:
        conn.close()

    for worker in threads:
        worker.join(2)


def send(conn, **msg):
    conn.sendall((json.dumps(msg) + '\n').encode())


def read(stream):
    return json.loads(stream.readline())


# Перевірка повідомлень та координат
def test_chat_and_position(peers):
    server, connect = peers

    a, ar = connect('A')
    b, br = connect('B')

    assert read(ar)['type'] == 'join'

    send(a, type='position', name='A', x=12.5, y=33.8)

    assert read(br) == dict(
        type='position',
        name='A',
        x=12.5,
        y=33.8
    )

    send(b, type='chat', name='B', text='Hello')

    assert read(ar)['text'] == 'Hello'
    assert server.positions['A'] == (12.5, 33.8)


# Перевірка неправильного повідомлення
def test_invalid_message(peers):
    _, connect = peers

    a, ar = connect('A')

    a.sendall(b'not json\n')

    assert read(ar)['type'] == 'error'

    send(a, type='position', name='A', x='bad', y=2)

    assert read(ar)['type'] == 'error'

    b, br = connect('B')

    assert read(ar)['type'] == 'join'

    send(a, type='chat', name='A', text='still alive')

    assert read(br)['text'] == 'still alive'


# Перевірка відключення клієнта
def test_disconnect(peers):
    server, connect = peers

    a, ar = connect('A')
    b, br = connect('B')

    assert read(ar)['type'] == 'join'

    send(a, type='position', name='A', x=1, y=2)

    assert read(br)['type'] == 'position'

    a.shutdown(socket.SHUT_RDWR)

    assert read(br) == dict(type='leave', name='A')

    assert 'A' not in server.positions


# Перевірка одночасного оновлення координат
def test_concurrent_positions(peers):
    server, connect = peers

    a, ar = connect('A')
    b, br = connect('B')

    assert read(ar)['type'] == 'join'

    t1 = threading.Thread(
        target=send,
        args=(a,),
        kwargs=dict(
            type='position',
            name='A',
            x=1,
            y=2
        )
    )

    t2 = threading.Thread(
        target=send,
        args=(b,),
        kwargs=dict(
            type='position',
            name='B',
            x=3,
            y=4
        )
    )

    t1.start()
    t2.start()

    t1.join()
    t2.join()

    assert read(ar)['name'] == 'B'
    assert read(br)['name'] == 'A'

    assert server.positions == {
        'A': (1, 2),
        'B': (3, 4)
    }