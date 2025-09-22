import discord
from discord.ext import commands
import asyncio
import datetime
import os

# Конфигурация
TOKEN = '123'              # ТОкен бота
TARGET_ROLE_ID = 123       # ID роли для мониторинга
GUILD_ID = None         # ID сервера (необязательно)
LOG_FILE = 'admin_activity_log.txt'

# Настройка интентов
intents = discord.Intents.default()
intents.members = True
intents.presences = True
intents.voice_states = True

# Создание бота (без команд)
bot = discord.Client(intents=intents)


def write_log(message):
    """Записывает сообщение в лог файл и выводит в консоль"""
    timestamp = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    log_message = f"[{timestamp}] {message}\n"

    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_message)

    print(log_message.strip())


def has_target_role(member):
    """Проверяет, есть ли у пользователя нужная роль"""
    if not member or not member.roles:
        return False

    return any(role.id == TARGET_ROLE_ID for role in member.roles)


def get_user_info(user):
    """Возвращает информацию о пользователе"""
    return f"{user.display_name} ({user.name}) [ID: {user.id}]"


@bot.event
async def on_ready():
    """Событие готовности бота"""
    write_log(f"Бот запущен! Авторизован как {bot.user}")
    write_log(f"Мониторинг роли ID: {TARGET_ROLE_ID}")

    # Проверяем доступные сервера и роли
    for guild in bot.guilds:
        write_log(f"Подключен к серверу: {guild.name} (ID: {guild.id})")

        # Ищем роль для мониторинга
        target_role = guild.get_role(TARGET_ROLE_ID)
        if target_role:
            write_log(f"✅ Найдена роль для мониторинга: {target_role.name}")
            members_with_role = [member for member in guild.members if target_role in member.roles]
            write_log(f"📊 Участников с этой ролью: {len(members_with_role)}")

            # Проверяем текущее состояние администраторов
            write_log("🔍 Проверка текущего состояния администраторов:")

            for member in members_with_role:
                user_info = get_user_info(member)
                write_log(f"  👤 {user_info}")

                # Проверяем статус
                status_emoji = {
                    discord.Status.online: '🟢',
                    discord.Status.idle: '🟡',
                    discord.Status.dnd: '🔴',
                    discord.Status.offline: '⚫'
                }

                status_text = {
                    discord.Status.online: 'в сети',
                    discord.Status.idle: 'не активен',
                    discord.Status.dnd: 'не беспокоить',
                    discord.Status.offline: 'не в сети'
                }

                emoji = status_emoji.get(member.status, '❓')
                status = status_text.get(member.status, str(member.status))
                write_log(f"    └─ Статус: {emoji} {status}")

                # Проверяем голосовые каналы
                if member.voice and member.voice.channel:
                    channel = member.voice.channel
                    write_log(f"    └─ 🔊 Находится в канале: {channel.name}")

                    # Показываем кто еще в канале
                    other_members = [m.display_name for m in channel.members if m != member]
                    if other_members:
                        write_log(f"       └─ С участниками: {', '.join(other_members)}")

                    # Показываем состояние микрофона/звука
                    voice_state = []
                    if member.voice.mute or member.voice.self_mute:
                        voice_state.append("🎤❌ микрофон выключен")
                    if member.voice.deaf or member.voice.self_deaf:
                        voice_state.append("🔈❌ звук выключен")

                    if voice_state:
                        write_log(f"       └─ {', '.join(voice_state)}")
                else:
                    write_log(f"    └─ 🔇 Не в голосовом канале")
        else:
            write_log(f"❌ РОЛЬ ID {TARGET_ROLE_ID} НЕ НАЙДЕНА на сервере {guild.name}")

    write_log("🚀 Мониторинг запущен!")
    write_log("=" * 60)


@bot.event
async def on_voice_state_update(member, before, after):
    """Отслеживание изменений в голосовых каналах"""

    # Проверяем активность отслеживаемых администраторов
    if has_target_role(member):
        user_info = get_user_info(member)

        # Подключение к голосовому каналу
        if before.channel is None and after.channel is not None:
            write_log(f"🔊 {user_info} подключился к каналу \"{after.channel.name}\"")

            # Записываем кто еще в канале
            channel_members = [m.display_name for m in after.channel.members if m != member]
            if channel_members:
                write_log(f"   └─ В канале также находятся: {', '.join(channel_members)}")

        # Отключение от голосового канала
        elif before.channel is not None and after.channel is None:
            write_log(f"🔇 {user_info} отключился от канала \"{before.channel.name}\"")

        # Переключение между каналами
        elif before.channel is not None and after.channel is not None and before.channel != after.channel:
            write_log(f"🔄 {user_info} переключился из \"{before.channel.name}\" в \"{after.channel.name}\"")

            # Записываем кто в новом канале
            channel_members = [m.display_name for m in after.channel.members if m != member]
            if channel_members:
                write_log(f"   └─ В канале \"{after.channel.name}\" находятся: {', '.join(channel_members)}")

        # Изменения состояния в том же канале
        elif before.channel is not None and after.channel is not None and before.channel == after.channel:
            # Изменение мута
            if before.mute != after.mute:
                status = "замутился" if after.mute else "размутился"
                write_log(f"🎤 {user_info} {status} в канале \"{after.channel.name}\"")

            # Изменение деафена
            if before.deaf != after.deaf:
                status = "отключил звук" if after.deaf else "включил звук"
                write_log(f"🔈 {user_info} {status} в канале \"{after.channel.name}\"")

            # Изменение self_mute
            if before.self_mute != after.self_mute:
                status = "выключил микрофон" if after.self_mute else "включил микрофон"
                write_log(f"🎙️ {user_info} {status} в канале \"{after.channel.name}\"")

            # Изменение self_deaf
            if before.self_deaf != after.self_deaf:
                status = "выключил наушники" if after.self_deaf else "включил наушники"
                write_log(f"🎧 {user_info} {status} в канале \"{after.channel.name}\"")

    # Отслеживание подключений к каналам где есть админы
    else:
        # Кто-то подключился к каналу
        if before.channel is None and after.channel is not None:
            # Проверяем, есть ли отслеживаемые админы в этом канале
            tracked_admins = [m for m in after.channel.members if has_target_role(m) and m != member]

            if tracked_admins:
                user_info = get_user_info(member)
                admin_names = [m.display_name for m in tracked_admins]
                write_log(
                    f"👤 {user_info} присоединился к каналу \"{after.channel.name}\" с админами: {', '.join(admin_names)}")

        # Кто-то отключился от канала
        elif before.channel is not None and after.channel is None:
            # Проверяем, остались ли отслеживаемые админы в канале
            tracked_admins = [m for m in before.channel.members if has_target_role(m)]

            if tracked_admins:
                user_info = get_user_info(member)
                admin_names = [m.display_name for m in tracked_admins]
                write_log(f"👋 {user_info} покинул канал \"{before.channel.name}\" с админами: {', '.join(admin_names)}")


@bot.event
async def on_member_update(before, after):
    """Отслеживание изменений статуса участников"""
    if not has_target_role(after):
        return

    user_info = get_user_info(after)

    # Проверяем изменение статуса
    if before.status != after.status:
        status_emoji = {
            discord.Status.online: '🟢',
            discord.Status.idle: '🟡',
            discord.Status.dnd: '🔴',
            discord.Status.offline: '⚫'
        }

        status_text = {
            discord.Status.online: 'в сети',
            discord.Status.idle: 'не активен',
            discord.Status.dnd: 'не беспокоить',
            discord.Status.offline: 'не в сети'
        }

        old_status = status_text.get(before.status, str(before.status))
        new_status = status_text.get(after.status, str(after.status))
        emoji = status_emoji.get(after.status, '❓')

        write_log(f"{emoji} {user_info} сменил статус с \"{old_status}\" на \"{new_status}\"")


@bot.event
async def on_member_join(member):
    """Отслеживание присоединения новых участников к серверу"""
    if has_target_role(member):
        user_info = get_user_info(member)
        write_log(f"➕ {user_info} присоединился к серверу")


@bot.event
async def on_member_remove(member):
    """Отслеживание выхода участников с сервера"""
    if has_target_role(member):
        user_info = get_user_info(member)
        write_log(f"➖ {user_info} покинул сервер")


@bot.event
async def on_disconnect():
    """Событие отключения бота"""
    write_log("⚠️ Бот отключился от Discord")


@bot.event
async def on_resumed():
    """Событие восстановления соединения"""
    write_log("🔄 Соединение с Discord восстановлено")


@bot.event
async def on_error(event, *args, **kwargs):
    """Обработка ошибок"""
    write_log(f"❌ ОШИБКА в событии {event}: {args}")


# Команды удалены - бот работает только как мониторинг

# Создание лог файла при запуске
def create_log_file():
    """Создает лог файл если его нет"""
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w', encoding='utf-8') as f:
            f.write("=== ЛОГ АКТИВНОСТИ АДМИНИСТРАТОРОВ ===\n")
            f.write(f"Запуск мониторинга: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n\n")


if __name__ == "__main__":
    create_log_file()

    # Автоматический перезапуск при сбоях
    while True:
        try:
            write_log("🔄 Запуск бота...")
            bot.run(TOKEN)
        except discord.LoginFailure:
            write_log("❌ ОШИБКА: Неверный токен бота!")
            write_log("🔑 Создайте новый токен в Discord Developer Portal")
            break
        except discord.ConnectionClosed:
            write_log("⚠️ Соединение закрыто, перезапуск через 10 секунд...")
            time.sleep(10)
        except Exception as e:
            write_log(f"❌ ОШИБКА запуска: {e}")
            write_log("🔄 Перезапуск через 15 секунд...")
            time.sleep(15)
