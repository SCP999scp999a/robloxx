import discord
from discord.ext import commands
import requests
import asyncio
from datetime import datetime

TOKEN = 'MTQ2NDMwMjA2Nzk3ODg2NjczOQ.G31zfI.W93pj693ahfHc-AMcIlUX0sirWVYmablS3agNw'  # ← เปลี่ยนตรงนี้!

# ✅ ช่องที่อนุญาต (เปลี่ยน ID ตรงนี้!)
ALLOWED_CHANNEL_ID = 1467416456286179470  # ID ช่อง discord.gg/room05280

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} เชื่อมต่อแล้ว! ใช้ !c <ชื่อRoblox>')
    print(f'📢 ทำงานเฉพาะช่อง ID: {ALLOWED_CHANNEL_ID}')

def format_date(created):
    months_th = ['มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน',
                 'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม']
    try:
        dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
        day = dt.day
        month = months_th[dt.month-1]
        year = dt.year + 543
        return f"{day} {month} {year}"
    except:
        return 'ไม่ทราบ'

async def get_profile_image(user_id):
    thumbnail_url = f"https://thumbnails.roblox.com/v1/users/avatar-headshot"
    params = {
        'userIds': user_id,
        'size': '420x420',
        'format': 'Png',
        'isCircular': 'false'
    }
    for attempt in range(5):
        try:
            resp = requests.get(thumbnail_url, params=params)
            data = resp.json()
            if data.get('data') and data['data'][0].get('imageUrl'):
                return data['data'][0]['imageUrl']
            await asyncio.sleep(0.5)
        except:
            await asyncio.sleep(0.5)
    return f"https://www.roblox.com/headshot-thumbnail/image?userId={user_id}&width=420&height=420&format=png"

# ✅ ตรวจสอบช่องก่อนรันคำสั่ง
async def check_channel(ctx):
    if ctx.channel.id != ALLOWED_CHANNEL_ID:
        embed = discord.Embed(
            title="❌ คำสั่งนี้ใช้ได้เฉพาะช่องที่กำหนด!",
            description=f"**ใช้คำสั่งในช่อง** <# {ALLOWED_CHANNEL_ID} > เท่านั้น\n`!c <ชื่อRoblox>`",
            color=0xff0000
        )
        embed.set_footer(text="บอทของคุณนัด | discord.gg/room05280")
        await ctx.send(embed=embed, delete_after=10)
        return False
    return True

@bot.command(name='c')
async def roblox_lookup(ctx, *, username):
    # ✅ ตรวจสอบช่องก่อน
    if not await check_channel(ctx):
        return

    try:
        # 1. หา User ID
        users_url = 'https://users.roblox.com/v1/usernames/users'
        payload = {'usernames': [username], 'excludeBannedUsers': True}
        users_resp = requests.post(users_url, json=payload)
        users_data = users_resp.json()

        if not users_data.get('data'):
            await ctx.send(f'❌ ไม่พบผู้ใช้: `{username}`')
            return

        user = users_data['data'][0]
        user_id = user['id']
        display_name = user.get('displayName', username)

        # 2. ข้อมูลพื้นฐาน
        profile_url = f'https://users.roblox.com/v1/users/{user_id}'
        profile_resp = requests.get(profile_url)
        profile_data = profile_resp.json()
        description = profile_data.get('description', 'ไม่มีคำอธิบาย')
        created = profile_data.get('created')

        # 3. เพื่อน + Followers
        friends_url = f'https://friends.roblox.com/v1/users/{user_id}/friends/count'
        friends_resp = requests.get(friends_url)
        friends_data = friends_resp.json()
        friends_count = friends_data.get('count', 0)

        followers_url = f'https://friends.roblox.com/v1/users/{user_id}/followers/count'
        followers_resp = requests.get(followers_url)
        followers_data = followers_resp.json()
        followers_count = followers_data.get('count', 0)

        # 4. กลุ่ม
        groups_url = f'https://groups.roblox.com/v1/users/{user_id}/groups/roles'
        groups_resp = requests.get(groups_url)
        groups_data = groups_resp.json()
        groups_list = [g['group']['name'] for g in groups_data.get('data', [])[:5]]

        # 5. สถานะ
        presence_url = f'https://presence.roblox.com/v1/presence/users'
        presence_payload = {'userIds': [user_id]}
        presence_resp = requests.post(presence_url, json=presence_payload)
        presence_data = presence_resp.json()

        status_text = "🔴 ออฟไลน์"
        if presence_data.get('data'):
            presence = presence_data['data'][0]
            presence_type = presence.get('userPresenceType', 0)
            game_instance_id = presence.get('gameInstanceId')
            place_id = presence.get('placeId')
            last_online = presence.get('lastOnline', '')

            if game_instance_id and place_id:
                status_text = f"🟡 เล่นเกมอยู่ (Place: {place_id})"
            elif presence_type == 3:
                status_text = "🔵 อยู่ใน Studio"
            elif presence_type == 1:
                try:
                    last_dt = datetime.fromisoformat(last_online.replace('Z', '+00:00'))
                    if (datetime.utcnow() - last_dt).total_seconds() < 300:
                        status_text = "🟢 ออนไลน์"
                except:
                    status_text = "🟢 ออนไลน์"

        # 6. Games
        universes_url = f'https://games.roblox.com/v1/games?creatorTargetId={user_id}&creatorType=1&limit=10'
        universes_resp = requests.get(universes_url)
        universes_data = universes_resp.json()
        universes = universes_data.get('data', [])
        universe_count = universes_data.get('totalCount', 0)

        # 7. รูปโปรไฟล์
        profile_image_url = await get_profile_image(user_id)

        # Embed รูปใหญ่
        profile_embed = discord.Embed(title=f"🖼️ {display_name} - รูปโปรไฟล์")
        profile_embed.set_image(url=profile_image_url)
        await ctx.send(embed=profile_embed)

        # Embed ข้อมูล
        embed = discord.Embed(title=f"🔍 {display_name}", color=0x00ff00)
        embed.set_thumbnail(url=profile_image_url)

        embed.add_field(name="👤 ชื่อผู้ใช้", value=f"`{username}`", inline=True)
        embed.add_field(name="🆔 ID", value=f"`{user_id}`", inline=True)
        embed.add_field(name="📅 สร้างบัญชี", value=format_date(created), inline=True)

        embed.add_field(name="👥 เพื่อน", value=f"`{friends_count:,}`", inline=True)
        embed.add_field(name="❤️ ติดตาม", value=f"`{followers_count:,}`", inline=True)
        embed.add_field(name="🟢 สถานะ", value=status_text, inline=True)

        embed.add_field(name="📝 คำอธิบาย", 
                       value=description[:1000] + '...' if len(description) > 1000 else description or 'ไม่มี', 
                       inline=False)

        groups_text = ', '.join(groups_list) if groups_list else 'ไม่มี'
        embed.add_field(name="🏛️ กลุ่ม", value=groups_text, inline=False)

        games_text = ', '.join([g['name'] for g in universes[:3]]) if universes else 'ไม่มี'
        embed.add_field(name=f"🎮 เกม ({universe_count})", value=games_text, inline=False)

        embed.add_field(name="🔗 โปรไฟล์", 
                       value=f"[👉 ดูที่นี่](https://www.roblox.com/users/{user_id}/profile)", 
                       inline=False)

        # Footer ผู้สร้าง
        embed.set_footer(
            text="""บอทนี้เป็นของคุณนัด | discord.gg/room05280 
บอทฟรี ใช้ภายในดิสที่อนุญาตเท่านั้น | คำสั่งที่ใช้ ต้องใช้ในช่องที่กำหนด 
พิม !c <ชื่อRoblox>""",
            icon_url="https://cdn.discordapp.com/embed/avatars/0.png"
        )

        await ctx.send(embed=embed)

    except Exception as e:
        await ctx.send(f'❌ เกิดข้อผิดพลาด: `{str(e)[:1000]}`')

bot.run(TOKEN)
