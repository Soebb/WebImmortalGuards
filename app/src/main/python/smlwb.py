"""Chaquopy entry point for the Web Immortal Guards local proxy."""
import ipaddress
import socket
import threading
import time

from engine.config import DEFAULT_CONFIG, config_from_json
from engine.dns_resolver import DnsOverHttpsResolver
from engine.fragment import send_fragmented

ACTIVE_CONFIG = DEFAULT_CONFIG
ACTIVE_SERVER = None
ENGINE_STOP_REQUESTED = False

listen_PORT = DEFAULT_CONFIG.listen_port
num_fragment = DEFAULT_CONFIG.max_fragments
fragment_sleep = DEFAULT_CONFIG.fragment_delay
is_logging = False
my_socket_timeout = DEFAULT_CONFIG.socket_timeout
first_time_sleep = 0.1
accept_time_sleep = 0.01
IP_DL_traffic = {}
IP_UL_traffic = {}


def log(*values):
    if is_logging:
        print(*values)


class DnsOverFragment:
    def __init__(self):
        proxy = "http://127.0.0.1:" + str(ACTIVE_CONFIG.listen_port)
        self.resolver = DnsOverHttpsResolver(ACTIVE_CONFIG, proxy_url=proxy)

    def query(self, server_name):
        try:
            resolved = self.resolver.query(server_name)
            log("DoH resolved", server_name, "->", resolved)
            return resolved
        except Exception as exc:
            log("DoH error for", server_name, repr(exc))
            return None


def my_downstream(backend_sock, client_sock):
    try:
        while True:
            data = backend_sock.recv(16384)
            if not data:
                break
            client_sock.sendall(data)
            peer_ip = backend_sock.getpeername()[0]
            IP_DL_traffic[peer_ip] = IP_DL_traffic.get(peer_ip, 0) + len(data)
    except (OSError, socket.error) as exc:
        log("downstream stopped:", repr(exc))
    finally:
        for connection in (backend_sock, client_sock):
            try:
                connection.close()
            except OSError:
                pass


def extract_server_name_and_port(data):
    first_line = data.split(b"\r\n", 1)[0].decode("iso-8859-1")
    parts = first_line.split()
    if len(parts) < 2:
        raise ValueError("Malformed proxy request line")
    authority = parts[1]
    if authority.startswith("["):
        closing = authority.find("]")
        if closing < 0 or authority[closing + 1:closing + 2] != ":":
            raise ValueError("Malformed IPv6 CONNECT authority")
        host = authority[1:closing]
        port_text = authority[closing + 2:]
    else:
        if ":" not in authority:
            raise ValueError("CONNECT authority has no port")
        host, port_text = authority.rsplit(":", 1)
    port = int(port_text)
    if not host or not (1 <= port <= 65535):
        raise ValueError("Invalid CONNECT destination")
    return host, port


class ThreadedServer:
    def __init__(self, host=None, port=None):
        self.config = ACTIVE_CONFIG
        self.DoH = DnsOverFragment()
        self.host = host or self.config.listen_host
        self.port = port or self.config.listen_port
        self._stop_event = threading.Event()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.settimeout(0.5)
        self.sock.bind((self.host, self.port))

    def listen(self):
        self.sock.listen(self.config.backlog)
        log("Local proxy listening at", self.host, self.port)
        while not self._stop_event.is_set():
            try:
                client_sock, _client_addr = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            client_sock.settimeout(self.config.socket_timeout)
            thread = threading.Thread(target=self.my_upstream, args=(client_sock,), daemon=True)
            thread.start()

    def stop(self):
        self._stop_event.set()
        try:
            self.sock.close()
        except OSError:
            pass

    def handle_client_request(self, client_socket):
        server_socket = None
        try:
            data = client_socket.recv(16384)
            if not data:
                return None
            first_line = data.split(b"\r\n", 1)[0].decode("iso-8859-1")
            parts = first_line.split()
            if len(parts) < 2:
                raise ValueError("Malformed proxy request")
            method = parts[0].upper()

            if method == "CONNECT":
                server_name, server_port = extract_server_name_and_port(data)
            elif method in ("GET", "POST"):
                target = parts[1]
                if target.startswith("http://"):
                    target = "https://" + target[len("http://"):]
                response = ("HTTP/1.1 302 Found\r\nLocation: " + target +
                            "\r\nProxy-agent: WebImmortalGuards/2.0\r\n\r\n")
                client_socket.sendall(response.encode("iso-8859-1"))
                return None
            else:
                client_socket.sendall(b"HTTP/1.1 405 Method Not Allowed\r\nConnection: close\r\n\r\n")
                return None

            try:
                server_ip = str(ipaddress.ip_address(server_name))
            except ValueError:
                server_ip = self.DoH.query(server_name)
            if not server_ip:
                raise OSError("DNS resolution failed for " + server_name)

            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.settimeout(my_socket_timeout)
            server_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            server_socket.connect((server_ip, server_port))
            client_socket.sendall(b"HTTP/1.1 200 Connection established\r\nProxy-agent: WebImmortalGuards/2.0\r\n\r\n")
            return server_socket
        except Exception as exc:
            log("proxy request failed:", repr(exc))
            try:
                client_socket.sendall(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
            except OSError:
                pass
            if server_socket is not None:
                try:
                    server_socket.close()
                except OSError:
                    pass
            try:
                client_socket.close()
            except OSError:
                pass
            return None

    def my_upstream(self, client_sock):
        backend_sock = self.handle_client_request(client_sock)
        if backend_sock is None:
            try:
                client_sock.close()
            except OSError:
                pass
            return

        try:
            peer_ip = backend_sock.getpeername()[0]
            IP_UL_traffic.setdefault(peer_ip, 0)
            time.sleep(first_time_sleep)
            first_payload = client_sock.recv(16384)
            if not first_payload:
                return
            downstream = threading.Thread(
                target=my_downstream, args=(backend_sock, client_sock), daemon=True
            )
            downstream.start()
            send_fragmented(
                first_payload,
                backend_sock,
                max_fragments=self.config.max_fragments,
                min_fragment_size=self.config.min_fragment_size,
                delay=self.config.fragment_delay,
            )
            IP_UL_traffic[peer_ip] += len(first_payload)

            while True:
                data = client_sock.recv(16384)
                if not data:
                    break
                backend_sock.sendall(data)
                IP_UL_traffic[peer_ip] += len(data)
        except (OSError, socket.error) as exc:
            log("upstream stopped:", repr(exc))
        finally:
            for connection in (backend_sock, client_sock):
                try:
                    connection.close()
                except OSError:
                    pass


def send_data_in_fragment(data, sock):
    """Backward-compatible wrapper retained for existing callers/tests."""
    send_fragmented(
        data,
        sock,
        max_fragments=ACTIVE_CONFIG.max_fragments,
        min_fragment_size=ACTIVE_CONFIG.min_fragment_size,
        delay=ACTIVE_CONFIG.fragment_delay,
    )


def configure(settings_json="{}"):
    global ACTIVE_CONFIG, ENGINE_STOP_REQUESTED
    if ACTIVE_SERVER is not None:
        raise RuntimeError("Stop the engine before changing its settings")
    ACTIVE_CONFIG = config_from_json(settings_json)
    ENGINE_STOP_REQUESTED = False
    log("Engine configuration loaded")
    return True


def main():
    global ACTIVE_SERVER
    if ENGINE_STOP_REQUESTED:
        return
    server = ThreadedServer()
    ACTIVE_SERVER = server
    if ENGINE_STOP_REQUESTED:
        server.stop()
        ACTIVE_SERVER = None
        return
    try:
        server.listen()
    finally:
        ACTIVE_SERVER = None


def stop():
    global ENGINE_STOP_REQUESTED
    ENGINE_STOP_REQUESTED = True
    server = ACTIVE_SERVER
    if server is not None:
        server.stop()
        deadline = time.monotonic() + 1.0
        while ACTIVE_SERVER is server and time.monotonic() < deadline:
            time.sleep(0.01)
