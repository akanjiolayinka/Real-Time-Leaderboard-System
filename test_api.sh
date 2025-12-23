#!/bin/bash
# Quick test script for the leaderboard API

BASE_URL="http://localhost:8000"

echo "🎮 Testing Real-Time Leaderboard API"
echo "===================================="
echo ""

# 1. Register user
echo "1️⃣  Registering user 'player1'..."
RESPONSE=$(curl -s -X POST "$BASE_URL/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"player1","password":"secret123"}')
TOKEN=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])" 2>/dev/null)

if [ -z "$TOKEN" ]; then
  echo "Registration response: $RESPONSE"
  echo "❌ Failed to get token"
  exit 1
fi

echo "✓ Token received: ${TOKEN:0:30}..."
echo ""

# 2. Submit scores
echo "2️⃣  Submitting scores to 'puzzle' game..."
for score in 100 250 150 300; do
  curl -s -X POST "$BASE_URL/score" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"game_id\":\"puzzle\",\"score\":$score}" > /dev/null
  echo "   Submitted score: $score"
done
echo ""

# 3. Get user rank
echo "3️⃣  Getting player rank..."
curl -s -X GET "$BASE_URL/leaderboard/puzzle/rank" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo ""

# 4. Get top players
echo "4️⃣  Getting top 5 players..."
curl -s -X GET "$BASE_URL/leaderboard/puzzle/top?limit=5" | python3 -m json.tool
echo ""

echo "✅ Test complete! Visit http://localhost:8000/docs for interactive API"
