# -*- coding: utf-8 -*-
# Développer par UWEZO BIDOGO THIERRY

import os
import sys
import traceback
import sqlite3
import hashlib
import uuid
import socket
import threading
import time
import platform as sys_platform
from datetime import datetime

# ==========================================================
# SYSTÈME AVANCÉ DE CAPTURE ET SAUVEGARDE DES ERREURS
# ==========================================================

def _default_storage_dir():
    base = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists("/data/data/org.uwezo.bidogoconnect/files"):
        target = "/data/data/org.uwezo.bidogoconnect/files/app_data"
    else:
        target = os.path.join(base, "bidogo_data")
    try:
        os.makedirs(target, exist_ok=True)
        return target
    except Exception:
        return base


STORAGE_DIR = _default_storage_dir()
LOG_FILE = os.path.join(STORAGE_DIR, "erreur_log.txt")
DB_FILE = os.path.join(STORAGE_DIR, "bidogo.db")


def configure_storage_dir(new_dir):
    global STORAGE_DIR, LOG_FILE, DB_FILE
    if not new_dir:
        return
    try:
        os.makedirs(new_dir, exist_ok=True)
        STORAGE_DIR = new_dir
        LOG_FILE = os.path.join(STORAGE_DIR, "erreur_log.txt")
        DB_FILE = os.path.join(STORAGE_DIR, "bidogo.db")
    except Exception:
        pass


def log_error(err_type, err_value, err_traceback):
    error_message = "".join(traceback.format_exception(err_type, err_value, err_traceback))

    sys_info = (
        f"--- RAPPORT D'ERREUR DÉTAILLÉ BIDOGO CONNECT ---\n"
        f"Date et heure : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
        f"Plateforme OS : {sys_platform.platform()}\n"
        f"Version Python : {sys_platform.python_version()}\n"
        f"Architecture : {sys_platform.machine()}\n"
        f"Dossier données : {STORAGE_DIR}\n"
        f"--------------------------------------------------\n\n"
        f"TRACEBACK COMPLET :\n{error_message}\n"
    )

    try:
        mode = "a" if os.path.exists(LOG_FILE) else "w"
        with open(LOG_FILE, mode, encoding="utf-8") as f:
            f.write(sys_info + "\n" + "=" * 60 + "\n\n")
    except Exception as e:
        print("Impossible d'écrire dans le fichier de log :", e)

    print("ERREUR CAPTURÉE ET SAUVEGARDÉE :\n", error_message)


sys.excepthook = log_error


from kivy.app import App
from kivy.utils import platform
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Ellipse, Line, StencilPush, StencilUse, StencilUnUse, StencilPop
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.uix.video import Video
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.uix.checkbox import CheckBox


# ==========================================================
# CONFIGURATION
# ==========================================================

Window.clearcolor = (0.02, 0.025, 0.04, 1)
try:
    Window.softinput_mode = "below_target"
except Exception:
    try:
        Window.softinput_mode = "resize"
    except Exception:
        pass

BG = (0.012, 0.020, 0.038, 1)
CARD = (0.035, 0.052, 0.082, 1)
INPUT = (0.020, 0.034, 0.057, 1)

WHITE = (0.94, 0.965, 1, 1)
GRAY = (0.57, 0.65, 0.76, 1)

BLUE = (0.12, 0.57, 0.92, 1)
ORANGE = (0.94, 0.57, 0.28, 1)
GREEN = (0.20, 0.78, 0.62, 1)
RED = (0.88, 0.29, 0.34, 1)

CURRENT_VERSION = "1.0"
MAX_INTERNET_FILE_SIZE = 1 * 1024 * 1024


# ==========================================================
# OUTILS & GESTIONNAIRE HYBRIDE & DÉCOUVERTE AUTOMATIQUE
# ==========================================================

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def date_now():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def get_media_files(exts):
    found = []
    dirs = [
        STORAGE_DIR,
        os.path.dirname(os.path.abspath(__file__)),
        "/sdcard/Download",
        "/sdcard/DCIM/Camera",
        "/sdcard/Pictures",
        "/sdcard/Recordings",
        "/sdcard/Voice Recorder",
    ]
    for d in dirs:
        if os.path.exists(d):
            try:
                for f in os.listdir(d):
                    if f.lower().endswith(exts):
                        full = os.path.join(d, f)
                        if full not in found:
                            found.append(full)
            except Exception:
                pass
    return found


def get_video_thumbnail(path):
    if not path or not os.path.isfile(path):
        return ""
    cache_dir = os.path.join(STORAGE_DIR, "bidogo_thumbnails")
    os.makedirs(cache_dir, exist_ok=True)
    target = os.path.join(
        cache_dir,
        hashlib.sha256(path.encode("utf-8", "ignore")).hexdigest()[:20] + ".jpg",
    )
    if os.path.isfile(target):
        return target
    if platform == "android":
        retriever = None
        try:
            from jnius import autoclass
            Retriever = autoclass("android.media.MediaMetadataRetriever")
            retriever = Retriever()
            retriever.setDataSource(path)
            bitmap = retriever.getFrameAtTime(1000000)
            if bitmap is not None:
                FileOutputStream = autoclass("java.io.FileOutputStream")
                BitmapCompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")
                stream = FileOutputStream(target)
                bitmap.compress(BitmapCompressFormat.JPEG, 82, stream)
                stream.close()
                return target if os.path.isfile(target) else ""
        except Exception as exc:
            print("Miniature vidéo indisponible:", exc)
        finally:
            try:
                if retriever:
                    retriever.release()
            except Exception:
                pass
    return ""


class HybridMeshNetworkManager:
    TCP_PORT = 5050
    UDP_PORT = 5051
    PROTOCOL_VERSION = 3
    MAX_HEADER = 2 * 1024 * 1024
    MAX_MEDIA = 100 * 1024 * 1024
    CHUNK = 64 * 1024

    def __init__(self, db_instance, port=5050):
        self.db = db_instance
        self.port = port
        self.internet_enabled = False
        self.server_running = False
        self.discovery_running = False
        self.server_thread = None
        self.discovery_thread = None
        self.peers = {}
        self.peers_lock = threading.RLock()
        self.seen_packets = set()
        self.seen_lock = threading.Lock()
        self._last_sync = {}
        self.media_dir = os.path.join(STORAGE_DIR, "received_media")
        os.makedirs(self.media_dir, exist_ok=True)

    def toggle_internet_mode(self):
        self.internet_enabled = not self.internet_enabled
        return self.internet_enabled

    def start_local_server(self):
        if self.server_running:
            return
        self.server_running = True
        self.discovery_running = True
        self.server_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.server_thread.start()
        self.discovery_thread = threading.Thread(target=self._discovery_loop, daemon=True)
        self.discovery_thread.start()

    def stop(self):
        self.server_running = False
        self.discovery_running = False

    @staticmethod
    def _recv_exact(sock, size):
        data = bytearray()
        while len(data) < size:
            part = sock.recv(min(65536, size - len(data)))
            if not part:
                raise ConnectionError("Connexion interrompue pendant le transfert")
            data.extend(part)
        return bytes(data)

    def _recv_packet(self, sock):
        import json
        size = int.from_bytes(self._recv_exact(sock, 4), "big")
        if size <= 0 or size > self.MAX_HEADER:
            raise ValueError("En-tête réseau invalide")
        packet = json.loads(self._recv_exact(sock, size).decode("utf-8"))
        media_size = int(packet.get("media_size", 0) or 0)
        if media_size:
            if media_size < 0 or media_size > self.MAX_MEDIA:
                raise ValueError("Fichier trop volumineux")
            expected_hash = str(packet.get("media_sha256", ""))
            name = os.path.basename(packet.get("media_name") or "media.bin")
            ext = os.path.splitext(name)[1][:12]
            safe_name = uuid.uuid4().hex + ext
            final_path = os.path.join(self.media_dir, safe_name)
            temp_path = final_path + ".part"
            digest = hashlib.sha256()
            remaining = media_size
            try:
                with open(temp_path, "wb") as f:
                    while remaining:
                        chunk = sock.recv(min(self.CHUNK, remaining))
                        if not chunk:
                            raise ConnectionError("Fichier incomplet")
                        f.write(chunk)
                        digest.update(chunk)
                        remaining -= len(chunk)
                if expected_hash and digest.hexdigest() != expected_hash:
                    raise ValueError("Contrôle SHA-256 incorrect")
                os.replace(temp_path, final_path)
            except Exception:
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
                raise
            packet["media_path"] = final_path
        return packet

    def _send_packet(self, peer_ip, packet):
        import json
        sock = None
        try:
            packet = dict(packet)
            media_path = packet.pop("_media_file", "")
            media_size = 0
            digest = ""
            if media_path:
                if not os.path.isfile(media_path):
                    raise FileNotFoundError(media_path)
                media_size = os.path.getsize(media_path)
                if media_size > self.MAX_MEDIA:
                    raise ValueError("Média supérieur à 100 Mo")
                h = hashlib.sha256()
                with open(media_path, "rb") as f:
                    for chunk in iter(lambda: f.read(self.CHUNK), b""):
                        h.update(chunk)
                digest = h.hexdigest()
                packet["media_size"] = media_size
                packet["media_name"] = os.path.basename(media_path)
                packet["media_sha256"] = digest
            raw = json.dumps(packet, ensure_ascii=False).encode("utf-8")
            if len(raw) > self.MAX_HEADER:
                raise ValueError("En-tête trop volumineux")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(25 if media_size else 8)
            sock.connect((peer_ip, self.port))
            sock.sendall(len(raw).to_bytes(4, "big") + raw)
            if media_path:
                with open(media_path, "rb") as f:
                    for chunk in iter(lambda: f.read(self.CHUNK), b""):
                        sock.sendall(chunk)
            sock.settimeout(8)
            ack_len = int.from_bytes(self._recv_exact(sock, 4), "big")
            if ack_len > 65536:
                raise ValueError("Accusé réseau invalide")
            ack = json.loads(self._recv_exact(sock, ack_len).decode("utf-8"))
            return bool(ack.get("ok"))
        except Exception as e:
            print(f"[BIDOGO NET] Envoi vers {peer_ip} échoué: {e}")
            return False
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

    def _listen_loop(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", self.port))
            server.listen(30)
            server.settimeout(1)
            print(f"[BIDOGO NET] TCP actif sur {self.port}")
            while self.server_running:
                try:
                    client, addr = server.accept()
                except socket.timeout:
                    continue
                threading.Thread(target=self._handle_client, args=(client, addr), daemon=True).start()
        except Exception as e:
            print("Erreur serveur local mesh :", e)
        finally:
            try:
                server.close()
            except Exception:
                pass

    def _handle_client(self, client, addr):
        import json
        ok = False
        try:
            client.settimeout(35)
            packet = self._recv_packet(client)
            self._handle_packet(packet, addr[0])
            ok = True
        except Exception as e:
            print("Erreur réception BIDOGO :", e)
        finally:
            try:
                raw = json.dumps({"ok": ok}, ensure_ascii=False).encode("utf-8")
                client.sendall(len(raw).to_bytes(4, "big") + raw)
            except Exception:
                pass
            try:
                client.close()
            except Exception:
                pass

    def _discovery_loop(self):
        threading.Thread(target=self._udp_listener, daemon=True).start()
        while self.discovery_running:
            self._broadcast_hello()
            self.get_peers()
            for _ in range(10):
                if not self.discovery_running:
                    break
                threading.Event().wait(1)

    def _udp_listener(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.bind(("", self.UDP_PORT))
            sock.settimeout(1)
            while self.discovery_running:
                try:
                    raw, addr = sock.recvfrom(8192)
                except socket.timeout:
                    continue
                except OSError:
                    break
                try:
                    import json
                    packet = json.loads(raw.decode("utf-8"))
                    if packet.get("type") == "BIDOGO_HELLO":
                        ip = addr[0]
                        if ip != self.get_local_ip():
                            self._register_peer(ip, packet.get("username", "Utilisateur"))
                            self._send_packet(
                                ip,
                                {
                                    "type": "HELLO_REPLY",
                                    "version": self.PROTOCOL_VERSION,
                                    "username": self.db.username(),
                                    "node_id": self.db.node_id(),
                                },
                            )
                except Exception as e:
                    print("Discovery UDP:", e)
        finally:
            try:
                sock.close()
            except Exception:
                pass

    def _broadcast_hello(self):
        import json
        data = json.dumps(
            {
                "type": "BIDOGO_HELLO",
                "version": self.PROTOCOL_VERSION,
                "username": self.db.username(),
                "node_id": self.db.node_id(),
            },
            ensure_ascii=False,
        ).encode("utf-8")
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            for address in self._broadcast_addresses():
                try:
                    sock.sendto(data, (address, self.UDP_PORT))
                except OSError:
                    pass
            sock.close()
        except Exception as e:
            print("Broadcast BIDOGO:", e)

    def _broadcast_addresses(self):
        addresses = {"255.255.255.255"}
        ip = self.get_local_ip()
        if ip and ip.count(".") == 3:
            parts = ip.split(".")
            addresses.add(".".join(parts[:3]) + ".255")
        addresses.update({"192.168.43.255", "192.168.49.255"})
        return addresses

    def _register_peer(self, ip, username):
        if not ip or ip == self.get_local_ip():
            return
        with self.peers_lock:
            self.peers[ip] = {"username": username or "Utilisateur", "last_seen": datetime.now().timestamp()}
        try:
            if username:
                self.db.add_contact(username)
        except Exception:
            pass

    def get_peers(self):
        now = datetime.now().timestamp()
        with self.peers_lock:
            stale = [ip for ip, info in self.peers.items() if now - info["last_seen"] > 60]
            for ip in stale:
                self.peers.pop(ip, None)
            return dict(self.peers)

    def get_local_ip(self):
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect(("1.1.1.1", 53))
            return sock.getsockname()[0]
        except Exception:
            return "127.0.0.1"
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

    def _packet_id(self):
        return str(uuid.uuid4())

    def _mark_seen(self, packet_id):
        if not packet_id:
            return True
        with self.seen_lock:
            if packet_id in self.seen_packets:
                return False
            self.seen_packets.add(packet_id)
            if len(self.seen_packets) > 5000:
                self.seen_packets.clear()
            return True

    def _handle_packet(self, packet, remote_ip):
        ptype = packet.get("type", "")
        if ptype in ("HELLO", "HELLO_REPLY"):
            self._register_peer(remote_ip, packet.get("username", "Utilisateur"))
            if ptype == "HELLO_REPLY":
                last = self._last_sync.get(remote_ip, 0)
                if time.time() - last > 30:
                    self._last_sync[remote_ip] = time.time()
                    self._send_sync(remote_ip)
            return
        packet_id = packet.get("packet_id")
        if packet_id and not self._mark_seen(packet_id):
            return
        if ptype == "SYNC_REQUEST":
            self._send_sync(remote_ip)
        elif ptype == "SYNC_DATA":
            self._receive_sync(packet.get("data", {}))
        elif ptype == "MESSAGE":
            self._receive_message(packet, remote_ip)

    def _send_sync(self, peer_ip):
        try:
            self._send_packet(
                peer_ip,
                {
                    "type": "SYNC_DATA",
                    "packet_id": self._packet_id(),
                    "sender_node": self.db.node_id(),
                    "data": self.db.export_sync_data(),
                },
            )
        except Exception as e:
            print("Erreur préparation synchronisation:", e)

    def _receive_sync(self, data):
        try:
            self.db.import_sync_data(data)
        except Exception as e:
            print("Erreur synchronisation:", e)

    def scan_and_send(self, sender, receiver, message, media_path="", media_type=""):
        return self.send_message("", sender, receiver, message, media_path, media_type)

    def send_message(self, peer_ip, sender, receiver, message, media_path="", media_type="", message_id=None):
        packet = {
            "type": "MESSAGE",
            "packet_id": self._packet_id(),
            "sender": sender,
            "receiver": receiver,
            "message": message,
            "media_path": "",
            "media_type": media_type or ("image" if media_path else "text"),
            "message_id": message_id or self._packet_id(),
            "ttl": 1,
            "origin_ip": self.get_local_ip(),
        }
        peers = self.get_peers()
        if peer_ip:
            targets = [peer_ip]
        else:
            targets = [ip for ip, info in peers.items() if info.get("username") == receiver]
        if not targets:
            self._broadcast_hello()
            try:
                self.db.add_to_relay_queue(sender, receiver, message, "", "text")
            except Exception as e:
                print("Queue locale:", e)
            return "redirected_to_mesh"
        delivered = False
        for ip in targets:
            outgoing = dict(packet)
            if media_path and os.path.isfile(media_path):
                outgoing["_media_file"] = media_path
            if self._send_packet(ip, outgoing):
                delivered = True
                break
        if not delivered:
            try:
                self.db.add_to_relay_queue(sender, receiver, message, "", "text")
            except Exception as e:
                print("Queue locale:", e)
            return "redirected_to_mesh"
        return "sent"

    def _receive_message(self, packet, remote_ip):
        sender = packet.get("sender", "")
        receiver = packet.get("receiver", "")
        if receiver != self.db.username() and receiver != "Groupe":
            return
        self._register_peer(remote_ip, sender)
        media_path = packet.get("media_path", "")
        media_type = packet.get("media_type", "text")
        self.db.add_incoming_message(
            sender,
            receiver,
            packet.get("message", ""),
            media_path,
            media_type,
            packet.get("message_id"),
        )


# ==========================================================
# PHOTO DE PROFIL CIRCULAIRE ET PARFAITEMENT ARRONDIE
# ==========================================================

class CircularAvatar(Image):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.allow_stretch = True
        self.keep_ratio = False

        with self.canvas.before:
            StencilPush()
            self.ellipse_stencil = Ellipse(pos=self.pos, size=self.size)
            StencilUse()

        with self.canvas.after:
            StencilUnUse()
            self.ellipse_stencil_pop = Ellipse(pos=self.pos, size=self.size)
            StencilPop()

        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.ellipse_stencil.pos = self.pos
        self.ellipse_stencil.size = self.size
        self.ellipse_stencil_pop.pos = self.pos
        self.ellipse_stencil_pop.size = self.size


# ==========================================================
# CARTE AUX ARRONDIS MODERNES
# ==========================================================

class Card(BoxLayout):
    def __init__(self, bg_color=CARD, radius_val=20, **kwargs):
        super().__init__(**kwargs)
        self.padding = dp(12)
        self.spacing = dp(7)
        self.radius_val = dp(radius_val)
        with self.canvas.before:
            Color(0, 0, 0, 0.30)
            self.shadow = RoundedRectangle(pos=self.pos, size=self.size, radius=[(self.radius_val, self.radius_val)] * 4)
            Color(*bg_color)
            self.background = RoundedRectangle(pos=self.pos, size=self.size, radius=[(self.radius_val, self.radius_val)] * 4)
        with self.canvas.after:
            Color(0.20, 0.48, 0.66, 0.30)
            self.outline = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius_val), width=0.8)
        self.bind(pos=self.update_background, size=self.update_background)

    def update_background(self, *args):
        self.shadow.pos = (self.x, self.y - dp(2))
        self.shadow.size = self.size
        self.background.pos = self.pos
        self.background.size = self.size
        self.outline.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius_val)


class AppButton(Button):
    def __init__(self, color=BLUE, radius=16, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.custom_color = color
        self.radius = dp(radius)
        self.color = WHITE
        self.bold = True
        self.font_size = sp(12)
        with self.canvas.before:
            Color(0.008, 0.018, 0.032, 1)
            self.shadow = RoundedRectangle(pos=self.pos, size=self.size, radius=[(self.radius, self.radius)] * 4)
            Color(*self.custom_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[(self.radius, self.radius)] * 4)
        with self.canvas.after:
            Color(1, 1, 1, 0.18)
            self.edge = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius), width=0.75)
        self.bind(pos=self.update_rect, size=self.update_rect, state=self.update_state)

    def update_rect(self, *args):
        self.shadow.pos = (self.x, self.y - dp(1))
        self.shadow.size = self.size
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.edge.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)

    def update_state(self, *args):
        if self.state == "down":
            self.rect.pos = (self.x, self.y - dp(1))
        else:
            self.rect.pos = self.pos


# ==========================================================
# BASE DE DONNÉES SÉCURISÉE & SÉCURITÉ DE COMPTE
# ==========================================================

class Database:
    def __init__(self):
        self.connection = sqlite3.connect(DB_FILE, check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        cursor = self.connection.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS account(
            id INTEGER PRIMARY KEY,
            username TEXT,
            password TEXT
        )
        """)

        try:
            cursor.execute("ALTER TABLE account ADD COLUMN profile_pic TEXT")
            cursor.execute("ALTER TABLE account ADD COLUMN secret_question TEXT")
            cursor.execute("ALTER TABLE account ADD COLUMN secret_answer TEXT")
            self.connection.commit()
        except sqlite3.OperationalError:
            pass

        cursor.execute("CREATE TABLE IF NOT EXISTS session(id INTEGER PRIMARY KEY, username TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS device_info(id INTEGER PRIMARY KEY, node_id TEXT UNIQUE)")

        cursor.execute("SELECT node_id FROM device_info LIMIT 1")
        if cursor.fetchone() is None:
            cursor.execute("INSERT INTO device_info(id,node_id) VALUES(1,?)", (str(uuid.uuid4()),))

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts(
            id TEXT PRIMARY KEY,
            username TEXT,
            content TEXT,
            date TEXT
        )
        """)

        for col_def in [
            ("media_path", "TEXT"),
            ("media_type", "TEXT"),
            ("likes", "INTEGER DEFAULT 0"),
            ("comments", "TEXT DEFAULT ''"),
        ]:
            try:
                cursor.execute(f"ALTER TABLE posts ADD COLUMN {col_def[0]} {col_def[1]}")
                self.connection.commit()
            except sqlite3.OperationalError:
                pass

        cursor.execute("CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE)")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages(
            id TEXT PRIMARY KEY,
            sender TEXT,
            receiver TEXT,
            message TEXT,
            date TEXT
        )
        """)

        for col_def in [
            ("media_path", "TEXT"),
            ("media_type", "TEXT"),
            ("status", "TEXT DEFAULT 'sent'"),
        ]:
            try:
                cursor.execute(f"ALTER TABLE messages ADD COLUMN {col_def[0]} {col_def[1]}")
                self.connection.commit()
            except sqlite3.OperationalError:
                pass

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS relay_queue(
            id TEXT PRIMARY KEY,
            sender TEXT,
            receiver TEXT,
            message TEXT,
            media_path TEXT,
            media_type TEXT,
            date TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS groups(
            id TEXT PRIMARY KEY,
            group_name TEXT UNIQUE,
            members TEXT,
            admin TEXT,
            date TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS group_messages(
            id TEXT PRIMARY KEY,
            group_name TEXT,
            sender TEXT,
            message TEXT,
            date TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS statuses(
            id TEXT PRIMARY KEY,
            username TEXT,
            content TEXT,
            media_path TEXT,
            media_type TEXT,
            bg_color TEXT,
            date TEXT
        )
        """)
        try:
            cursor.execute("ALTER TABLE statuses ADD COLUMN media_path TEXT")
            cursor.execute("ALTER TABLE statuses ADD COLUMN media_type TEXT")
            cursor.execute("ALTER TABLE statuses ADD COLUMN bg_color TEXT")
            self.connection.commit()
        except sqlite3.OperationalError:
            pass

        self.connection.commit()

    def account_exists(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM account LIMIT 1")
        return cursor.fetchone() is not None

    def create_account(self, username, password, secret_question, secret_answer):
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO account(username, password, profile_pic, secret_question, secret_answer) VALUES(?,?,?,?,?)",
            (username, hash_password(password), "", secret_question, hash_password(secret_answer)),
        )
        self.connection.commit()

    def check_login(self, username, password):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM account WHERE username=? AND password=?",
            (username, hash_password(password)),
        )
        row = cursor.fetchone()
        if row:
            self.save_session(username)
            return True
        return False

    def get_secret_question(self, username):
        cursor = self.connection.cursor()
        cursor.execute("SELECT secret_question FROM account WHERE username=?", (username,))
        row = cursor.fetchone()
        return row[0] if row and row[0] else ""

    def reset_password(self, username, secret_answer, new_password):
        cursor = self.connection.cursor()
        cursor.execute("SELECT secret_answer FROM account WHERE username=?", (username,))
        row = cursor.fetchone()
        if row and row[0] == hash_password(secret_answer):
            cursor.execute("UPDATE account SET password=? WHERE username=?", (hash_password(new_password), username))
            self.connection.commit()
            return True
        return False

    def save_session(self, username):
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM session")
        cursor.execute("INSERT INTO session(username) VALUES(?)", (username,))
        self.connection.commit()

    def get_current_session(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT username FROM session LIMIT 1")
        row = cursor.fetchone()
        return row[0] if row else None

    def clear_session(self):
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM session")
        self.connection.commit()

    def username(self):
        session_user = self.get_current_session()
        if session_user:
            return session_user
        cursor = self.connection.cursor()
        cursor.execute("SELECT username FROM account LIMIT 1")
        row = cursor.fetchone()
        return row[0] if row else "Utilisateur"

    def get_profile_pic(self, user):
        cursor = self.connection.cursor()
        cursor.execute("SELECT profile_pic FROM account WHERE username=?", (user,))
        row = cursor.fetchone()
        return row[0] if row and row[0] else ""

    def update_profile_pic(self, path):
        cursor = self.connection.cursor()
        cursor.execute("UPDATE account SET profile_pic=? WHERE username=?", (path, self.username()))
        self.connection.commit()

    def add_post(self, content, media_path="", media_type=""):
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO posts(id, username, content, date, media_path, media_type, likes, comments)
            VALUES(?,?,?,?,?,?,0,'')
            """,
            (str(uuid.uuid4()), self.username(), content, date_now(), media_path, media_type),
        )
        self.connection.commit()

    def get_posts(self):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT id, username, content, date, media_path, media_type, likes, comments FROM posts ORDER BY rowid DESC"
        )
        return cursor.fetchall()

    def update_post_likes(self, post_id, likes):
        cursor = self.connection.cursor()
        cursor.execute("UPDATE posts SET likes=? WHERE id=?", (likes, post_id))
        self.connection.commit()

    def update_post_comments(self, post_id, comments):
        cursor = self.connection.cursor()
        cursor.execute("UPDATE posts SET comments=? WHERE id=?", (comments, post_id))
        self.connection.commit()

    def add_contact(self, username):
        cursor = self.connection.cursor()
        cursor.execute("INSERT OR IGNORE INTO contacts(username) VALUES(?)", (username,))
        self.connection.commit()

    def get_contacts(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT username FROM contacts ORDER BY username")
        return cursor.fetchall()

    def add_message(self, receiver, message, media_path="", media_type="", status="sent"):
        message_id = str(uuid.uuid4())
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO messages(id, sender, receiver, message, date, media_path, media_type, status)
            VALUES(?,?,?,?,?,?,?,?)
            """,
            (message_id, self.username(), receiver, message, date_now(), media_path, media_type, status),
        )
        self.connection.commit()
        return message_id

    def add_incoming_message(self, sender, receiver, message, media_path="", media_type="text", message_id=None):
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT OR IGNORE INTO messages(id, sender, receiver, message, date, media_path, media_type, status)
            VALUES(?,?,?,?,?,?,?,?)
            """,
            (
                message_id or str(uuid.uuid4()),
                sender,
                receiver,
                message,
                date_now(),
                media_path,
                media_type or ("image" if media_path else "text"),
                "received",
            ),
        )
        self.connection.commit()

    def add_to_relay_queue(self, sender, receiver, message, media_path="", media_type="text"):
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO relay_queue(id, sender, receiver, message, media_path, media_type, date)
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                str(uuid.uuid4()),
                sender,
                receiver,
                message,
                media_path,
                media_type or ("image" if media_path else "text"),
                date_now(),
            ),
        )
        self.connection.commit()

    def get_messages(self, user):
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT sender, receiver, message, date, media_path, media_type
            FROM messages
            WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?)
            ORDER BY rowid
            """,
            (self.username(), user, user, self.username()),
        )
        return cursor.fetchall()

    def node_id(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT node_id FROM device_info WHERE id=1")
        row = cursor.fetchone()
        return row[0] if row else ""

    def export_sync_data(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT id,username,content,date,media_path,media_type,likes,comments FROM posts")
        posts = [list(r) for r in cursor.fetchall()]
        cursor.execute("SELECT id,username,content,media_path,media_type,bg_color,date FROM statuses")
        statuses = [list(r) for r in cursor.fetchall()]
        cursor.execute("SELECT id,sender,receiver,message,date,media_path,media_type,status FROM messages")
        messages = [list(r) for r in cursor.fetchall()]
        cursor.execute("SELECT id,group_name,members,admin,date FROM groups")
        groups = [list(r) for r in cursor.fetchall()]
        cursor.execute("SELECT id,group_name,sender,message,date FROM group_messages")
        group_messages = [list(r) for r in cursor.fetchall()]
        return {
            "posts": posts,
            "statuses": statuses,
            "messages": messages,
            "groups": groups,
            "group_messages": group_messages,
        }

    def import_sync_data(self, data):
        cursor = self.connection.cursor()
        for r in data.get("posts", []):
            if len(r) >= 8:
                cursor.execute(
                    "INSERT OR IGNORE INTO posts(id,username,content,date,media_path,media_type,likes,comments) VALUES(?,?,?,?,?,?,?,?)",
                    tuple(r[:8]),
                )
        for r in data.get("statuses", []):
            if len(r) >= 7:
                cursor.execute(
                    "INSERT OR IGNORE INTO statuses(id,username,content,media_path,media_type,bg_color,date) VALUES(?,?,?,?,?,?,?)",
                    tuple(r[:7]),
                )
        for r in data.get("messages", []):
            if len(r) >= 8:
                cursor.execute(
                    "INSERT OR IGNORE INTO messages(id,sender,receiver,message,date,media_path,media_type,status) VALUES(?,?,?,?,?,?,?,?)",
                    tuple(r[:8]),
                )
        for r in data.get("groups", []):
            if len(r) >= 5:
                cursor.execute(
                    "INSERT OR IGNORE INTO groups(id,group_name,members,admin,date) VALUES(?,?,?,?,?)",
                    tuple(r[:5]),
                )
        for r in data.get("group_messages", []):
            if len(r) >= 5:
                cursor.execute(
                    "INSERT OR IGNORE INTO group_messages(id,group_name,sender,message,date) VALUES(?,?,?,?,?)",
                    tuple(r[:5]),
                )
        self.connection.commit()

    def create_group(self, group_name, members_list):
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT OR REPLACE INTO groups(id,group_name,members,admin,date) VALUES(?,?,?,?,?)",
            (str(uuid.uuid4()), group_name, ",".join(members_list), self.username(), date_now()),
        )
        self.connection.commit()

    def get_groups(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT group_name, members, admin FROM groups ORDER BY group_name")
        return cursor.fetchall()

    def add_group_message(self, group_name, message):
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO group_messages VALUES(?,?,?,?,?)",
            (str(uuid.uuid4()), group_name, self.username(), message, date_now()),
        )
        self.connection.commit()

    def get_group_messages(self, group_name):
        cursor = self.connection.cursor()
        cursor.execute("SELECT sender,message,date FROM group_messages WHERE group_name=? ORDER BY rowid", (group_name,))
        return cursor.fetchall()

    def add_status(self, content, media_path="", media_type="", bg_color="orange"):
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO statuses(id, username, content, media_path, media_type, bg_color, date) VALUES(?,?,?,?,?,?,?)",
            (str(uuid.uuid4()), self.username(), content, media_path, media_type, bg_color, date_now()),
        )
        self.connection.commit()

    def get_statuses(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT username, content, media_path, media_type, bg_color, date FROM statuses ORDER BY rowid DESC")
        return cursor.fetchall()


# ==========================================================
# ÉCRANS CONNEXION / INSCRIPTION & RÉCUPÉRATION SÉCURISÉE
# ==========================================================

class LoginScreen(Screen):
    def __init__(self, database, **kwargs):
        super().__init__(**kwargs)
        self.database = database

        root = BoxLayout(orientation="vertical", padding=[dp(25), dp(40), dp(25), dp(20)], spacing=dp(10))
        root.add_widget(Label(text="BIDOGO connect", markup=True, color=ORANGE, font_size=sp(34), size_hint_y=None, height=dp(60)))

        card = Card(orientation="vertical", spacing=dp(12), size_hint_y=None, height=dp(310), radius_val=24)
        card.add_widget(Label(text="Connexion sécurisée", color=BLUE, bold=True, font_size=sp(18), size_hint_y=None, height=dp(25)))

        self.username = TextInput(hint_text="Nom d'utilisateur", multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(45))
        self.password = TextInput(hint_text="Code secret", password=True, multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(45))

        card.add_widget(self.username)
        card.add_widget(self.password)

        button = AppButton(text="SE CONNECTER", color=BLUE, radius=20, size_hint_y=None, height=dp(45))
        button.bind(on_release=self.login)
        card.add_widget(button)

        forgot_btn = Button(text="🔒 Code secret oublié ?", background_normal="", background_color=(0, 0, 0, 0), color=GRAY, size_hint_y=None, height=dp(30))
        forgot_btn.bind(on_release=self.open_forgot_password_popup)
        card.add_widget(forgot_btn)

        register = Button(text="Créer un compte sécurisé", background_normal="", background_color=(0, 0, 0, 0), color=ORANGE, size_hint_y=None, height=dp(30))
        register.bind(on_release=lambda x: setattr(self.manager, "current", "register"))
        card.add_widget(register)

        root.add_widget(card)
        root.add_widget(Widget())
        self.add_widget(root)

    def login(self, *args):
        username = self.username.text.strip()
        password = self.password.text.strip()
        if self.database.check_login(username, password):
            self.manager.current = "main"
        else:
            self.popup("Erreur", "Nom d'utilisateur ou code secret incorrect.")

    def open_forgot_password_popup(self, *args):
        layout = BoxLayout(orientation="vertical", padding=dp(15), spacing=dp(10))
        layout.add_widget(Label(text="Récupération du compte", color=ORANGE, bold=True, font_size=sp(16)))

        u_input = TextInput(hint_text="Votre nom d'utilisateur", multiline=False, background_color=INPUT, foreground_color=WHITE, size_hint_y=None, height=dp(40))
        layout.add_widget(u_input)

        q_label = Label(text="Question secrète : (Entrez le nom d'abord)", color=GRAY, font_size=sp(11), size_hint_y=None, height=dp(30))
        layout.add_widget(q_label)

        ans_input = TextInput(hint_text="Votre réponse secrète", multiline=False, background_color=INPUT, foreground_color=WHITE, size_hint_y=None, height=dp(40))
        layout.add_widget(ans_input)

        new_p_input = TextInput(hint_text="Nouveau code secret", password=True, multiline=False, background_color=INPUT, foreground_color=WHITE, size_hint_y=None, height=dp(40))
        layout.add_widget(new_p_input)

        popup = Popup(title="Sécurité & Récupération", content=layout, size_hint=(0.9, 0.7))

        def load_question(instance, value):
            q = self.database.get_secret_question(value.strip())
            q_label.text = f"Question : {q}" if q else "Utilisateur introuvable."

        u_input.bind(text=load_question)

        reset_btn = AppButton(text="Réinitialiser le code", color=BLUE, radius=16, size_hint_y=None, height=dp(40))

        def do_reset(instance):
            u = u_input.text.strip()
            ans = ans_input.text.strip()
            npw = new_p_input.text.strip()
            if self.database.reset_password(u, ans, npw):
                popup.dismiss()
                self.popup("Succès", "Code secret réinitialisé avec succès ! Connectez-vous.")
            else:
                self.popup("Erreur", "Réponse secrète incorrecte.")

        reset_btn.bind(on_release=do_reset)
        layout.add_widget(reset_btn)
        popup.open()

    def popup(self, title, message):
        Popup(title=title, content=Label(text=message, color=WHITE), size_hint=(0.85, 0.30)).open()


class RegisterScreen(Screen):
    def __init__(self, database, **kwargs):
        super().__init__(**kwargs)
        self.database = database

        root = BoxLayout(orientation="vertical", padding=[dp(25), dp(30), dp(25), dp(20)], spacing=dp(10))
        root.add_widget(Label(text="BIDOGO connect", markup=True, color=ORANGE, font_size=sp(34), size_hint_y=None, height=dp(60)))

        card = Card(orientation="vertical", spacing=dp(10), size_hint_y=None, height=dp(360), radius_val=24)
        card.add_widget(Label(text="Créer un compte sécurisé", color=WHITE, bold=True, font_size=sp(18), size_hint_y=None, height=dp(25)))

        self.username = TextInput(hint_text="Nom d'utilisateur", multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(42))
        self.password = TextInput(hint_text="Code secret (4 car. min)", password=True, multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(42))
        self.secret_question = TextInput(hint_text="Question secrète (ex: Nom de ton animal ?)", multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(42))
        self.secret_answer = TextInput(hint_text="Réponse secrète", multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(42))

        card.add_widget(self.username)
        card.add_widget(self.password)
        card.add_widget(self.secret_question)
        card.add_widget(self.secret_answer)

        button = AppButton(text="CRÉER MON COMPTE", color=ORANGE, radius=20, size_hint_y=None, height=dp(42))
        button.bind(on_release=self.register)
        card.add_widget(button)

        back = Button(text="← Retour à la connexion", background_normal="", background_color=(0, 0, 0, 0), color=BLUE, size_hint_y=None, height=dp(30))
        back.bind(on_release=lambda x: setattr(self.manager, "current", "login"))
        card.add_widget(back)

        root.add_widget(card)
        root.add_widget(Widget())
        self.add_widget(root)

    def register(self, *args):
        username = self.username.text.strip()
        password = self.password.text.strip()
        question = self.secret_question.text.strip()
        answer = self.secret_answer.text.strip()

        if len(username) < 2:
            self.popup("Erreur", "Nom d'utilisateur trop court.")
            return
        if len(password) < 4:
            self.popup("Erreur", "Le code secret doit avoir au moins 4 caractères.")
            return
        if not question or not answer:
            self.popup("Erreur", "Veuillez définir une question et une réponse secrète.")
            return
        if self.database.account_exists():
            self.popup("Compte", "Un compte existe déjà sur cet appareil.")
            return

        self.database.create_account(username, password, question, answer)
        self.popup("Succès", "Compte sécurisé créé avec succès !")
        self.manager.current = "login"

    def popup(self, title, message):
        Popup(title=title, content=Label(text=message, color=WHITE), size_hint=(0.85, 0.30)).open()


# ==========================================================
# ÉCRAN PRINCIPAL
# ==========================================================

class MainScreen(Screen):
    def __init__(self, database, hybrid_net, **kwargs):
        super().__init__(**kwargs)
        self.database = database
        self.network = hybrid_net

        self.selected_media_path = ""
        self.selected_media_type = ""
        self.selected_status_bg = "orange"

        self.main = BoxLayout(orientation="vertical")
        self.add_widget(self.main)
        self.home()

    def get_avatar_widget(self, username, size=dp(38)):
        pic = self.database.get_profile_pic(username)
        if pic and os.path.exists(pic):
            return CircularAvatar(source=pic, size_hint_x=None, width=size, size_hint_y=None, height=size)
        return Button(
            text=username[:1].upper(),
            background_normal="",
            background_color=BLUE,
            color=WHITE,
            size_hint_x=None,
            width=size,
            size_hint_y=None,
            height=size,
        )

    def open_media_viewer(self, path, m_type):
        layout = Card(bg_color=BG, orientation="vertical", padding=dp(15), spacing=dp(10), radius_val=20)

        top = BoxLayout(size_hint_y=None, height=dp(35))
        top.add_widget(Label(text=f"Média : {os.path.basename(path)}", color=ORANGE, bold=True, halign="left"))
        close_b = Button(text="✕", background_normal="", background_color=(0, 0, 0, 0), color=WHITE, font_size=sp(18), size_hint_x=None, width=dp(35))
        top.add_widget(close_b)
        layout.add_widget(top)

        if m_type == "image" and os.path.exists(path):
            layout.add_widget(Image(source=path, allow_stretch=True, keep_ratio=True))
        elif m_type == "audio":
            aud_box = Card(bg_color=CARD, orientation="vertical", spacing=dp(8), radius_val=16)
            aud_box.add_widget(Label(text="🎙 Message Vocal", color=GREEN, bold=True, font_size=sp(16), halign="center"))
            aud_box.add_widget(Label(text=f"Fichier audio : {path}", color=WHITE, halign="center"))
            layout.add_widget(aud_box)
        else:
            vid_box = Card(bg_color=CARD, orientation="vertical", spacing=dp(8), radius_val=16)
            vid_box.add_widget(Label(text="🎬 Lecture vidéo", color=ORANGE, bold=True, font_size=sp(16), halign="center", size_hint_y=None, height=dp(30)))
            try:
                player = Video(source=path, state="play", options={"eos": "stop"}, allow_stretch=True)
                player.size_hint_y = 1
                vid_box.add_widget(player)
            except Exception as exc:
                vid_box.add_widget(Label(text=f"Lecture intégrée indisponible : {exc}", color=WHITE, halign="center"))
            layout.add_widget(vid_box)

        popup = Popup(title="", content=layout, size_hint=(0.95, 0.85), separator_height=0)
        close_b.bind(on_release=lambda x: popup.dismiss())
        popup.open()

    def open_audio_browser(self, receiver):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        layout.add_widget(Label(text="Sélectionner un message vocal :", color=WHITE, bold=True, size_hint_y=None, height=dp(28)))

        scroll = ScrollView(size_hint_y=None, height=dp(220))
        box = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        files = get_media_files((".mp3", ".wav", ".m4a", ".aac", ".ogg"))
        popup = Popup(title="Messages Vocaux", content=layout, size_hint=(0.9, 0.65))

        if not files:
            box.add_widget(Label(text="Aucun fichier audio trouvé.", color=RED, halign="center"))
        else:
            for f_path in files:
                btn = AppButton(text=f"🎙 {os.path.basename(f_path)}", color=GREEN, radius=16, size_hint_y=None, height=dp(38))

                def select_audio(x, path=f_path, u=receiver, pop=popup):
                    pop.dismiss()
                    msg_id = self.database.add_message(u, "", path, "audio")
                    self.network.send_message("", self.database.username(), u, "", path, "audio", msg_id)
                    self.chat(u)

                btn.bind(on_release=select_audio)
                box.add_widget(btn)

        scroll.add_widget(box)
        layout.add_widget(scroll)

        close_btn = AppButton(text="Fermer", color=GRAY, radius=16, size_hint_y=None, height=dp(38))
        close_btn.bind(on_release=lambda x: popup.dismiss())
        layout.add_widget(close_btn)
        popup.open()

    def header(self, title):
        bar = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(92), padding=[dp(12), dp(4)], spacing=dp(4))
        top_row = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(6))

        menu = Button(text="☰", font_size=sp(18), background_normal="", background_color=(0, 0, 0, 0), color=WHITE, size_hint_x=None, width=dp(30))
        menu.bind(on_release=lambda x: self.menu())
        top_row.add_widget(menu)

        logo_box = BoxLayout(spacing=dp(6), size_hint_x=None, width=dp(142))
        logo_box.add_widget(Label(text="☍", color=ORANGE, font_size=sp(20), size_hint_x=None, width=dp(20)))
        title_box = BoxLayout(orientation="vertical", spacing=dp(0))
        title_box.add_widget(Label(text="[b]BIDOGO[/b]", markup=True, color=ORANGE, font_size=sp(16), halign="left"))
        title_box.add_widget(Label(text="C O N N E C T  ·  SOCIAL", color=GRAY, font_size=sp(7.5), halign="left"))
        logo_box.add_widget(title_box)
        top_row.add_widget(logo_box)

        top_row.add_widget(Widget())

        search = Button(text="⌕", font_size=sp(18), background_normal="", background_color=(0, 0, 0, 0), color=WHITE, size_hint_x=None, width=dp(30))
        search.bind(on_release=lambda x: self.search())
        top_row.add_widget(search)

        notif = Button(text="🔔", font_size=sp(14), background_normal="", background_color=(0, 0, 0, 0), color=WHITE, size_hint_x=None, width=dp(30))
        notif.bind(on_release=lambda x: self.notifications())
        top_row.add_widget(notif)

        avatar = self.get_avatar_widget(self.database.username(), size=dp(32))
        if isinstance(avatar, Button):
            avatar.bind(on_release=lambda x: self.profile())
        top_row.add_widget(avatar)
        bar.add_widget(top_row)

        mode_row = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
        net_text = "📶 Internet (<1Mo): ACTIF" if self.network.internet_enabled else "📴 Internet (<1Mo): INACTIF"
        net_color = GREEN if self.network.internet_enabled else GRAY

        self.mode_btn = AppButton(text=net_text, color=net_color, radius=12, font_size=sp(9.5))
        self.mode_btn.bind(on_release=self.switch_internet_mode)
        mode_row.add_widget(self.mode_btn)

        mode_row.add_widget(Label(text="* Boîte Noire Sécurisée active", color=ORANGE, font_size=sp(8), halign="left"))
        bar.add_widget(mode_row)
        return bar

    def switch_internet_mode(self, instance):
        enabled = self.network.toggle_internet_mode()
        instance.text = "📶 Internet (<1Mo): ACTIF" if enabled else "📴 Internet (<1Mo): INACTIF"
        instance.custom_color = GREEN if enabled else GRAY
        instance.canvas.before.clear()
        with instance.canvas.before:
            Color(*instance.custom_color)
            instance.rect = RoundedRectangle(pos=instance.pos, size=instance.size, radius=[(instance.radius, instance.radius)] * 4)

    def navigation(self):
        nav = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(4), padding=[dp(5), dp(5)])
        with nav.canvas.before:
            Color(0.025, 0.045, 0.072, 1)
            RoundedRectangle(pos=nav.pos, size=nav.size, radius=[(dp(18), dp(18)), (dp(18), dp(18)), (0, 0), (0, 0)])

        pages = [
            ("⌂\nAccueil", self.home, ORANGE),
            ("♧\nAmis", self.friends, GRAY),
            ("✉\nChat", self.chats, GRAY),
            ("◉\nStatuts", self.statuses, GRAY),
            ("☰\nMenu", self.menu, GRAY),
        ]
        for text, function, col in pages:
            button = Button(text=text, font_size=sp(10), background_normal="", background_color=(0, 0, 0, 0), color=col, bold=True)
            button.bind(on_release=lambda x, f=function: f())
            nav.add_widget(button)
        return nav

    def home(self):
        self.main.clear_widgets()
        page = BoxLayout(orientation="vertical")
        page.add_widget(self.header("BIDOGO connect"))

        scroll = ScrollView(do_scroll_x=False)
        content = BoxLayout(orientation="vertical", spacing=dp(11), padding=[dp(10), dp(12)], size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        stories_scroll = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(95))
        stories = BoxLayout(spacing=dp(8), size_hint_x=None, padding=[dp(2), dp(2)])
        stories.bind(minimum_width=stories.setter("width"))
        stories.add_widget(self.story_card("Ma story", "+", self.open_status_popup, is_add=True))

        for user, content_text, media_path, media_type, bg_color, date in self.database.get_statuses()[:10]:
            stories.add_widget(
                self.story_card(
                    user,
                    content_text,
                    lambda u=user, c=content_text, mp=media_path, mt=media_type, bg=bg_color: self.view_status_modal(u, c, mp, mt, bg),
                    is_add=False,
                    media_thumb=media_path if media_type == "image" else "",
                    bg_name=bg_color,
                )
            )
        stories_scroll.add_widget(stories)
        content.add_widget(stories_scroll)

        composer = Card(orientation="vertical", size_hint_y=None, height=dp(220), radius_val=22, spacing=dp(10))
        composer.padding = [dp(12), dp(17), dp(12), dp(12)]

        top_c = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
        top_c.add_widget(self.get_avatar_widget(self.database.username(), size=dp(30)))
        top_c.add_widget(Label(text="[b]Quoi de neuf ?[/b]", markup=True, color=WHITE, font_size=sp(12), halign="left"))
        composer.add_widget(top_c)

        self.post_input = TextInput(
            hint_text="Écrivez votre publication ici...",
            multiline=True,
            background_color=INPUT,
            foreground_color=WHITE,
            hint_text_color=GRAY,
            size_hint_y=None,
            height=dp(92),
            padding=[dp(13), dp(12), dp(13), dp(12)],
            font_size=sp(15),
            cursor_color=ORANGE,
        )
        composer.add_widget(self.post_input)

        self.media_preview_label = Label(text="Aucun média sélectionné", color=GRAY, font_size=sp(9), halign="left", size_hint_y=None, height=dp(16))
        composer.add_widget(self.media_preview_label)

        actions = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        photo_btn = AppButton(text="▧ Photo", color=(0.08, 0.12, 0.20, 1), radius=16)
        video_btn = AppButton(text="▶ Vidéo", color=(0.08, 0.12, 0.20, 1), radius=16)
        publish_btn = AppButton(text="Publier", color=ORANGE, radius=16)
        photo_btn.bind(on_release=lambda x: self.open_media_browser("image"))
        video_btn.bind(on_release=lambda x: self.open_media_browser("video"))
        publish_btn.bind(on_release=self.publish)
        actions.add_widget(photo_btn)
        actions.add_widget(video_btn)
        actions.add_widget(publish_btn)
        composer.add_widget(actions)
        content.add_widget(composer)

        posts = self.database.get_posts()
        if not posts:
            empty = Card(orientation="vertical", size_hint_y=None, height=dp(100), radius_val=18)
            empty.add_widget(Label(text="Bienvenue sur BIDOGO connect 👋", color=WHITE, bold=True, font_size=sp(14)))
            empty.add_widget(Label(text="Aucune publication pour le moment.", color=GRAY, font_size=sp(11)))
            content.add_widget(empty)
        else:
            for post in posts:
                content.add_widget(self.post_card(post))

        scroll.add_widget(content)
        page.add_widget(scroll)
        page.add_widget(self.navigation())
        self.main.add_widget(page)

    def story_card(self, name, subtitle, function, is_add=False, media_thumb="", bg_name="orange"):
        box = BoxLayout(orientation="vertical", size_hint=(None, None), size=(dp(72), dp(90)), spacing=dp(2))
        col_map = {
            "orange": (0.95, 0.42, 0.12, 1),
            "bleu": (0.10, 0.40, 0.95, 1),
            "vert": (0.15, 0.75, 0.38, 1),
            "rouge": (0.90, 0.15, 0.20, 1),
        }
        card_bg = (0.2, 0.25, 0.35, 1) if is_add else col_map.get(bg_name, (0.95, 0.42, 0.12, 1))
        if media_thumb and os.path.exists(media_thumb):
            avatar = CircularAvatar(source=media_thumb, size_hint_y=None, height=dp(54))
        else:
            preview_text = "+" if is_add else (subtitle[:12] + "..." if len(subtitle) > 12 else subtitle)
            avatar = AppButton(text=preview_text, color=card_bg, radius=14, font_size=sp(9.5), size_hint_y=None, height=dp(54))
        avatar.bind(on_release=lambda x: function())
        box.add_widget(avatar)
        display_name = "Ma story" if is_add else (name[:9] + ".." if len(name) > 9 else name)
        box.add_widget(Label(text=display_name, color=WHITE, font_size=sp(9), halign="center"))
        return box

    def open_status_popup(self, *args):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        layout.add_widget(Label(text="Créer un Statut / Story", color=ORANGE, bold=True, font_size=sp(16)))
        status_input = TextInput(hint_text="Tapez votre texte de statut...", multiline=True, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY, size_hint_y=None, height=dp(70))
        layout.add_widget(status_input)
        layout.add_widget(Label(text="Couleur de fond :", color=GRAY, font_size=sp(10), size_hint_y=None, height=dp(20)))

        colors_grid = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(38))
        for name, col_key, col_rgb in [
            ("Orange", "orange", (0.95, 0.42, 0.12, 1)),
            ("Bleu", "bleu", (0.10, 0.40, 0.95, 1)),
            ("Vert", "vert", (0.15, 0.75, 0.38, 1)),
            ("Rouge", "rouge", (0.90, 0.15, 0.20, 1)),
        ]:
            b = AppButton(text=name, color=col_rgb, radius=14, font_size=sp(9))
            b.bind(on_release=lambda x, ck=col_key: setattr(self, "selected_status_bg", ck))
            colors_grid.add_widget(b)
        layout.add_widget(colors_grid)

        popup_status = Popup(title="Nouveau Statut", content=layout, size_hint=(0.9, 0.6))
        publish_status_btn = AppButton(text="Publier le Statut", color=ORANGE, radius=16, size_hint_y=None, height=dp(38))

        def save_status_action(instance):
            txt = status_input.text.strip()
            if not txt:
                return
            self.database.add_status(txt, "", "text", self.selected_status_bg)
            popup_status.dismiss()
            self.home()

        publish_status_btn.bind(on_release=save_status_action)
        layout.add_widget(publish_status_btn)
        popup_status.open()

    def view_status_modal(self, username, content, media_path, media_type, bg_color):
        col_map = {
            "orange": (0.95, 0.42, 0.12, 1),
            "bleu": (0.10, 0.40, 0.95, 1),
            "vert": (0.15, 0.75, 0.38, 1),
            "rouge": (0.90, 0.15, 0.20, 1),
        }
        layout = Card(bg_color=col_map.get(bg_color, (0.95, 0.42, 0.12, 1)), orientation="vertical", padding=dp(15), spacing=dp(10), radius_val=20)
        top = BoxLayout(size_hint_y=None, height=dp(35))
        top.add_widget(Label(text=f"[b]{username}[/b]", markup=True, color=WHITE, font_size=sp(15), halign="left"))
        close_b = Button(text="✕", background_normal="", background_color=(0, 0, 0, 0), color=WHITE, font_size=sp(18), size_hint_x=None, width=dp(35))
        top.add_widget(close_b)
        layout.add_widget(top)

        if media_path and os.path.exists(media_path) and media_type == "image":
            layout.add_widget(Image(source=media_path, allow_stretch=True, keep_ratio=True))
        else:
            layout.add_widget(Label(text=content, color=WHITE, font_size=sp(20), halign="center", valign="middle"))

        popup = Popup(title="", content=layout, size_hint=(0.95, 0.8), separator_height=0)
        close_b.bind(on_release=lambda x: popup.dismiss())
        popup.open()

    def open_media_browser(self, m_type, callback_type="post", target_user=""):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        layout.add_widget(Label(text=f"Galerie visuelle ({m_type}) :", color=WHITE, bold=True, size_hint_y=None, height=dp(25)))

        scroll = ScrollView(size_hint_y=None, height=dp(320))
        box = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        exts = (".png", ".jpg", ".jpeg") if m_type == "image" else (".mp4", ".mkv", ".avi")
        files = get_media_files(exts)
        popup = Popup(title=f"Choisir {m_type}", content=layout, size_hint=(0.95, 0.85))

        if not files:
            box.add_widget(Label(text=f"Aucune {m_type} trouvée.", color=RED, halign="center"))
        else:
            for f_path in files:
                item_card = Card(bg_color=CARD, orientation="vertical", size_hint_y=None, height=dp(130), radius_val=12)
                if m_type == "image":
                    thumb = Image(source=f_path, size_hint_y=None, height=dp(85), allow_stretch=True, keep_ratio=True)
                else:
                    thumb_path = get_video_thumbnail(f_path)
                    thumb = Image(source=thumb_path, size_hint_y=None, height=dp(85), allow_stretch=True, keep_ratio=True) if thumb_path else Label(text="🎬 [Vidéo]", color=ORANGE, bold=True, size_hint_y=None, height=dp(85))
                item_card.add_widget(thumb)

                btn = AppButton(text="Sélectionner", color=BLUE, radius=10, size_hint_y=None, height=dp(32))
                if callback_type == "post":
                    btn.bind(on_release=lambda x, p=f_path, t=m_type, pop=popup: self.set_post_media(p, t, pop))
                elif callback_type == "profile":
                    btn.bind(on_release=lambda x, p=f_path, pop=popup: self.set_profile_media(p, pop))
                elif callback_type == "chat":
                    btn.bind(on_release=lambda x, p=f_path, t=m_type, u=target_user, pop=popup: self.send_chat_media(p, t, u, pop))
                item_card.add_widget(btn)
                box.add_widget(item_card)

        scroll.add_widget(box)
        layout.add_widget(scroll)
        close_btn = AppButton(text="Fermer", color=GRAY, radius=16, size_hint_y=None, height=dp(36))
        close_btn.bind(on_release=lambda x: popup.dismiss())
        layout.add_widget(close_btn)
        popup.open()

    def set_post_media(self, path, m_type, popup):
        self.selected_media_path = path
        self.selected_media_type = m_type
        self.media_preview_label.text = f"✔ Média sélectionné : {os.path.basename(path)}"
        popup.dismiss()

    def set_profile_media(self, path, popup):
        self.database.update_profile_pic(path)
        popup.dismiss()
        self.home()

    def send_chat_media(self, path, m_type, receiver, popup):
        msg_id = self.database.add_message(receiver, "", path, m_type)
        self.network.send_message("", self.database.username(), receiver, "", path, m_type, msg_id)
        popup.dismiss()
        self.chat(receiver)

    def post_card(self, post):
        post_id, username, content_text, date, media_path, media_type, likes_count, comments_str = post
        card = Card(orientation="vertical", spacing=dp(6), size_hint_y=None, height=dp(190), radius_val=16)
        header = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        header.add_widget(self.get_avatar_widget(username, size=dp(36)))
        info = BoxLayout(orientation="vertical")
        info.add_widget(Label(text=f"[b]{username}[/b]", markup=True, color=WHITE, font_size=sp(13), halign="left"))
        info.add_widget(Label(text=f"{date} · 🌐", color=GRAY, font_size=sp(9), halign="left"))
        header.add_widget(info)
        card.add_widget(header)

        if content_text:
            card.add_widget(Label(text=content_text, color=WHITE, font_size=sp(12.5), halign="left", valign="top"))

        actions = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(4))
        like_btn = Button(text=f"👍 J'aime ({likes_count})", background_normal="", background_color=(0, 0, 0, 0), color=GRAY, font_size=sp(10.5))
        like_btn.bind(on_release=lambda x, pid=post_id, lc=likes_count: (self.database.update_post_likes(pid, lc + 1), self.home()))
        actions.add_widget(like_btn)
        card.add_widget(actions)
        return card

    def publish(self, *args):
        text = self.post_input.text.strip()
        if not text and not self.selected_media_path:
            self.popup("Publication", "Écris quelque chose ou joins un média.")
            return
        self.database.add_post(text, self.selected_media_path, self.selected_media_type)
        self.selected_media_path = ""
        self.selected_media_type = ""
        self.post_input.text = ""
        self.media_preview_label.text = "Aucun média sélectionné"
        self.home()

    def friends(self):
        self.main.clear_widgets()
        page = BoxLayout(orientation="vertical")
        page.add_widget(self.header("Amis"))
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(10), dp(12)], size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        add_card = Card(orientation="vertical", size_hint_y=None, height=dp(100), radius_val=18)
        row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        name_input = TextInput(hint_text="Nom d'utilisateur", multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY)
        add = AppButton(text="Ajouter", color=BLUE, radius=16, size_hint_x=None, width=dp(80))
        add.bind(on_release=lambda x: (self.database.add_contact(name_input.text.strip()), self.friends()) if name_input.text.strip() else None)
        row.add_widget(name_input)
        row.add_widget(add)
        add_card.add_widget(row)
        box.add_widget(add_card)

        for contact in self.database.get_contacts():
            u = contact[0]
            card = Card(size_hint_y=None, height=dp(55), radius_val=16)
            card.add_widget(self.get_avatar_widget(u, size=dp(40)))
            card.add_widget(Label(text=u, color=WHITE))
            chat_btn = AppButton(text="Chat", color=BLUE, radius=14, size_hint_x=None, width=dp(65))
            chat_btn.bind(on_release=lambda x, usr=u: self.chat(usr))
            card.add_widget(chat_btn)
            box.add_widget(card)

        scroll.add_widget(box)
        page.add_widget(scroll)
        page.add_widget(self.navigation())
        self.main.add_widget(page)

    def chats(self):
        self.main.clear_widgets()
        page = BoxLayout(orientation="vertical")
        page.add_widget(self.header("Messages & Groupes"))
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        for contact in self.database.get_contacts():
            u = contact[0]
            card = Card(size_hint_y=None, height=dp(55), radius_val=16)
            card.add_widget(self.get_avatar_widget(u, size=dp(40)))
            card.add_widget(Label(text=u, color=WHITE))
            open_btn = AppButton(text="Ouvrir", color=BLUE, radius=14, size_hint_x=None, width=dp(70))
            open_btn.bind(on_release=lambda x, usr=u: self.chat(usr))
            card.add_widget(open_btn)
            box.add_widget(card)

        scroll.add_widget(box)
        page.add_widget(scroll)
        page.add_widget(self.navigation())
        self.main.add_widget(page)

    def chat(self, username):
        self.main.clear_widgets()
        page = BoxLayout(orientation="vertical", spacing=0)
        page.add_widget(self.header(username))

        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True, bar_width=dp(3))
        messages = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(12), dp(14), dp(12), dp(16)], size_hint_y=None)
        messages.bind(minimum_height=messages.setter("height"))

        for sender, receiver, message, date, media_path, media_type in self.database.get_messages(username):
            mine = sender == self.database.username()
            row = BoxLayout(size_hint_y=None, height=dp(72), padding=[dp(2), dp(4), dp(2), dp(4)])
            if mine:
                row.add_widget(Widget())
            bubble = Card(orientation="vertical", size_hint_x=None, width=min(Window.width * 0.80, dp(280)), radius_val=18)
            if message:
                bubble.add_widget(Label(text=message, color=WHITE, halign="left", font_size=sp(14)))
            bubble.add_widget(Label(text=date, color=GRAY, font_size=sp(9), halign="right"))
            row.add_widget(bubble)
            if not mine:
                row.add_widget(Widget())
            messages.add_widget(row)

        scroll.add_widget(messages)
        page.add_widget(scroll)

        composer = BoxLayout(size_hint_y=None, height=dp(60), padding=[dp(9), dp(8)], spacing=dp(8))
        btn_m = Button(text="📎", font_size=sp(17), background_normal="", background_color=CARD, color=WHITE, size_hint_x=None, width=dp(42))
        btn_m.bind(on_release=lambda x: self.open_media_browser("image", callback_type="chat", target_user=username))
        message_input = TextInput(hint_text="Écrire un message...", multiline=False, background_color=INPUT, foreground_color=WHITE, hint_text_color=GRAY)
        send = AppButton(text="➤", color=BLUE, radius=16, size_hint_x=None, width=dp(48))
        send.bind(on_release=lambda x: self.send_message(username, message_input))
        composer.add_widget(btn_m)
        composer.add_widget(message_input)
        composer.add_widget(send)
        page.add_widget(composer)
        page.add_widget(self.navigation())
        self.main.add_widget(page)

    def send_message(self, username, input_widget):
        message = input_widget.text.strip()
        if not message and not self.selected_media_path:
            return
        message_id = self.database.add_message(username, message, self.selected_media_path, self.selected_media_type, status="sent")
        result = self.network.send_message("", self.database.username(), username, message, self.selected_media_path, self.selected_media_type, message_id)
        if result == "redirected_to_mesh":
            self.popup("Boîte Noire", "Message/Média routé vers le réseau maillé de proximité (0 data).")
        self.selected_media_path = ""
        self.selected_media_type = ""
        input_widget.text = ""
        self.chat(username)

    def statuses(self):
        self.main.clear_widgets()
        page = BoxLayout(orientation="vertical")
        page.add_widget(self.header("Statuts"))
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))
        for username, content, media_path, media_type, bg_color, date in self.database.get_statuses():
            card = Card(orientation="vertical", size_hint_y=None, height=dp(75), radius_val=16)
            card.add_widget(Label(text=f"[b]{username}[/b] - {date}", markup=True, color=WHITE, font_size=sp(11)))
            card.add_widget(Label(text=content or "Média multimédia partagé", color=GRAY, font_size=sp(10)))
            box.add_widget(card)
        scroll.add_widget(box)
        page.add_widget(scroll)
        page.add_widget(self.navigation())
        self.main.add_widget(page)

    def menu(self):
        self.main.clear_widgets()
        page = BoxLayout(orientation="vertical")
        page.add_widget(self.header("Menu"))
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        profile = Card(orientation="vertical", size_hint_y=None, height=dp(100), radius_val=18)
        profile.add_widget(Label(text=self.database.username(), color=WHITE, bold=True, font_size=sp(18)))
        profile.add_widget(Label(text=f"BIDOGO connect (v{CURRENT_VERSION})", color=GRAY, font_size=sp(11)))
        box.add_widget(profile)

        for text, function in [
            ("⌂  Accueil", self.home),
            ("♧  Mes amis", self.friends),
            ("✉  Messages", self.chats),
            ("◉  Statuts", self.statuses),
            ("⚙  Mon profil", self.profile),
            ("↪  Déconnexion", self.logout),
        ]:
            button = Button(text=text, background_normal="", background_color=CARD, color=WHITE, size_hint_y=None, height=dp(45))
            button.bind(on_release=lambda x, f=function: f())
            box.add_widget(button)

        scroll.add_widget(box)
        page.add_widget(scroll)
        page.add_widget(self.navigation())
        self.main.add_widget(page)

    def search(self):
        self.popup("Recherche", "Utilisez l'onglet Amis pour filtrer vos contacts.")

    def profile(self):
        self.open_media_browser("image", callback_type="profile")

    def notifications(self):
        self.popup("Notifications", "Aucune nouvelle notification.")

    def logout(self):
        self.database.clear_session()
        self.manager.current = "login"

    def popup(self, title, message):
        Popup(title=title, content=Label(text=message, color=WHITE, halign="center", valign="middle"), size_hint=(0.85, 0.3)).open()


# ==========================================================
# APPLICATION
# ==========================================================

class BidogoApp(App):
    def build(self, **kwargs):
        self.title = "BIDOGO connect"
        configure_storage_dir(self.user_data_dir)

        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                    Permission.RECORD_AUDIO,
                    Permission.ACCESS_WIFI_STATE,
                    Permission.CHANGE_WIFI_STATE,
                    Permission.ACCESS_NETWORK_STATE,
                    Permission.INTERNET,
                ])
            except Exception:
                pass

        database = Database()
        hybrid_net = HybridMeshNetworkManager(database, port=5050)
        hybrid_net.start_local_server()

        manager = ScreenManager(transition=FadeTransition(duration=0.15))
        manager.add_widget(LoginScreen(database, name="login"))
        manager.add_widget(RegisterScreen(database, name="register"))
        manager.add_widget(MainScreen(database, hybrid_net, name="main"))

        if not database.account_exists():
            manager.current = "register"
        elif database.get_current_session():
            manager.current = "main"
        else:
            manager.current = "login"

        return manager


if __name__ == "__main__":
    BidogoApp().run()
