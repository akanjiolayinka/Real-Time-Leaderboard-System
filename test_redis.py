"""Test Redis cloud connection"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test_connection():
    from app.config import settings
    from redis.asyncio import Redis
    
    print("=" * 60)
    print("REDIS CONNECTION TEST")
    print("=" * 60)
    print(f"Redis URL: {settings.redis_url[:30]}...{settings.redis_url[-20:]}")
    print(f"Host: {settings.redis_host}")
    print(f"Port: {settings.redis_port}")
    print(f"Password: {'*' * min(len(settings.redis_password), 20)}")
    print("=" * 60)
    
    redis = Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=10,
        socket_keepalive=True,
        retry_on_timeout=True
    )
    
    try:
        print("\n🔌 Connecting to Redis...")
        pong = await redis.ping()
        print(f"✓ Connection successful! PING response: {pong}")
        
        print("\n📝 Testing SET/GET...")
        await redis.set("test_key", "Hello from leaderboard!")
        value = await redis.get("test_key")
        print(f"✓ SET/GET test: {value}")
        
        print("\n🏆 Testing leaderboard operations (ZADD/ZREVRANGE)...")
        await redis.zadd("test_leaderboard", {"player1": 100, "player2": 250, "player3": 175})
        top = await redis.zrevrange("test_leaderboard", 0, 2, withscores=True)
        print(f"✓ Top 3 players: {top}")
        
        print("\n🧹 Cleaning up test data...")
        await redis.delete("test_key", "test_leaderboard")
        
        print("\n" + "=" * 60)
        print("✅ ALL REDIS OPERATIONS WORKING!")
        print("=" * 60)
        print("\nYou can now start the server with:")
        print("  uvicorn app.main:app --reload")
        
    except Exception as e:
        print("\n" + "=" * 60)
        print("❌ CONNECTION FAILED")
        print("=" * 60)
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check your Redis Cloud dashboard for the correct endpoint")
        print("2. Verify the password is correct")
        print("3. Update .env with the full connection URL:")
        print("   REDIS_URL=redis://:YOUR_PASSWORD@your-endpoint:port/0")
        
    finally:
        await redis.aclose()

if __name__ == "__main__":
    asyncio.run(test_connection())
