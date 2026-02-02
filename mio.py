import random
import asyncio
from mcrcon import MCRcon, MCRconException
from TikTokLive import TikTokLiveClient
from TikTokLive.events import GiftEvent

# ======================
# CONFIG
# ======================
TIKTOK_USER = "TiktokUsernameHere"
TARGET_PLAYER = "minecraftPlayerNameHere"

RCON_HOST = "rcon.iphost"
RCON_PORT = "port"
RCON_PASSWORD = "RconPasswordHere"

# ======================
# GLOBALS
# ======================
rcon = None
event_queue = asyncio.Queue()
shutdown_event = asyncio.Event()

# ======================
# RCON
# ======================
def init_rcon():
    global rcon
    try:
        rcon = MCRcon(RCON_HOST, RCON_PASSWORD, port=RCON_PORT)
        rcon.connect()
        print("[✓] RCON conectado")
    except Exception as e:
        print(f"[RCON ERROR] {e}")

def send_rcon(cmd: str):
    try:
        if rcon:
            rcon.command(cmd)
    except MCRconException as e:
        print(f"[RCON CMD ERROR] {e}")

# ======================
# SPAWN MOBS
# ======================
def spawn_mob(mob_type: str, count: int, username: str = ""):
    """
    Spawns mobs in the game with a clean custom name for each mob.
    """
    for _ in range(count):
        if username:
            safe_name = username.replace('"', '\\"')  # Escapar comillas en nombres de usuario
            # Generar un formato limpio para el nombre
            cmd = f'execute at {TARGET_PLAYER} run summon {mob_type} ~ ~ ~ {{CustomName:{{"text":"{safe_name}: "}},"CustomNameVisible":1}}'
        else:
            cmd = f"execute at {TARGET_PLAYER} run summon {mob_type}"
        send_rcon(cmd)
    print(f"[+] Spawned {count}x {mob_type}" + (f" (by {username})" if username else ""))

# ======================
# WORKER
# ======================
async def rcon_worker():
    print("⚙️ RCON worker activo")
    while not shutdown_event.is_set():
        event = await event_queue.get()
        try:
            event_type = event["type"]
            combo = event.get("combo", 1)
            username = event.get("username", "")

            if event_type == "rose":
                spawn_mob("zombie", combo, username)
            elif event_type == "doughnut":
                spawn_mob("spider", 50 * combo, username)
            elif event_type == "hat_and_mustache":
                spawn_mob("skeleton", 100 * combo, username)
            elif event_type == "money_gun":
                spawn_mob("creeper", 500 * combo, username)
            elif event_type == "galaxy":
                spawn_mob("witch", 1000 * combo, username)
        finally:
            event_queue.task_done()

# ======================
# TIKTOK
# ======================
client = TikTokLiveClient(unique_id=TIKTOK_USER)

@client.on(GiftEvent)
async def on_gift(event: GiftEvent):
    try:
        gift_name = event.gift.name.lower()  # Convertir nombre del regalo a minúsculas
        combo = event.repeat_count or 1

        print(f"[DEBUG] Nombre del regalo: '{gift_name}', Combo: {combo}, Finalizado: {event.repeat_end}")
        print(f"🎁 {event.user.nickname} envió {gift_name} x{combo} (end={event.repeat_end})")

        # Caso especial: Procesar sin esperar end=1
        if "hat and mustache" in gift_name:
            await event_queue.put({"type": "hat_and_mustache", "combo": combo, "username": event.user.nickname})
            return  # Procesa y regresa para evitar duplicados

        if "money gun" in gift_name:
            await event_queue.put({"type": "money_gun", "combo": combo, "username": event.user.nickname})
            return  # Procesa inmediatamente sin esperar end=1

        if "galaxy" in gift_name:
            await event_queue.put({"type": "galaxy", "combo": combo, "username": event.user.nickname})
            return  # Procesa inmediatamente sin esperar end=1

        # Procesar normalmente cuando el combo termine (end=1)
        if event.repeat_end == 1:
            if "rose" in gift_name:
                await event_queue.put({"type": "rose", "combo": combo, "username": event.user.nickname})
            elif "doughnut" in gift_name:
                await event_queue.put({"type": "doughnut", "combo": combo, "username": event.user.nickname})
            else:
                print(f"🎁 Regalo sin acción: {gift_name}")
        else:
            print("   [IGNORADO] Regalo no procesado (combo incompleto)")

    except Exception as e:
        print(f"[GIFT ERROR] {e}")

# ======================
# MAIN
# ======================
async def main():
    init_rcon()
    asyncio.create_task(rcon_worker())

    print("🚀 Conectando a TikTok Live...")
    await client.start()

    print("🟢 Escuchando eventos (CTRL+C para salir)")
    await shutdown_event.wait()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⛔ Cerrando sistema...")
        shutdown_event.set()
    finally:
        if rcon:
            rcon.disconnect()
            print("[✓] RCON cerrado")