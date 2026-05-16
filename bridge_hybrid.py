import asyncio
import logging
import sys
import json
import urllib.request
from datetime import datetime

# =================================================================
# VERIFIED HERMES GATEWAY 2026 CONFIG
# =================================================================
HERMES_GATEWAY_URL = "http://127.0.0.1:8642/v1/chat/completions"
API_KEY = "classic-mac"
MODEL_NAME = "hermes-agent" 
# =================================================================

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("HermesRetroBridge")

def get_hermes_response(user_text):
    system_instruction = "You are on a vintage Mac. Reply in plain text, under 50 words."
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_text}
        ]
    }
    try:
        req = urllib.request.Request(
            HERMES_GATEWAY_URL, 
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            return res_data['choices'][0]['message']['content']
    except Exception:
        return "Gateway is unreachable."

async def handle_client(reader, writer):
    try:
        data = await reader.read(8192)
        if not data: return
        raw_str = data.decode('mac_roman', errors='ignore').strip()
        
        # Current UTC time in the exact format the official server uses
        timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
        
        if raw_str.startswith("TEST:"):
            writer.write(b"SUCCESS:Connected\n")
        elif raw_str.startswith("GET_ANNOUNCEMENT:"):
            writer.write(b"SUCCESS:Hermes Gateway Online\n")
        elif raw_str.startswith("CONV_CHAT:"):
            parts = raw_str.split(":", 3)
            if len(parts) >= 4:
                user_msg = parts[3].strip()
                logger.info(f"Inbound: {user_msg}")
                
                loop = asyncio.get_event_loop()
                reply = await loop.run_in_executor(None, get_hermes_response, user_msg)
                
                # Clean the reply for the colon-delimited format
                # We replace colons with dashes to avoid confusing the Mac's parser
                clean_reply = (reply or "...").replace("\n", " ").replace("\r", "").replace(":", "-")
                
                # ─── THE MAGIC SPOOF ───
                # We mirror the official RAW BYTES exactly
                full_response = (
                    f"SUCCESS:TIME={timestamp}:"
                    f"USER_SEQ=99:"
                    f"AI_SEQ=100:"
                    f"UPDATED={timestamp}:"
                    f"MSG={clean_reply}\n"
                )
                
                writer.write(full_response.encode('mac_roman'))
                logger.info(f"Outbound (Spoofed): {clean_reply}")
        else:
            writer.write(b"SUCCESS:ACK\n")
        
        await writer.drain()
    except Exception as e:
        logger.error(f"Error: {e}")
    finally:
        writer.close()

async def main():
    server = await asyncio.start_server(handle_client, '0.0.0.0', 9999)
    logger.info("=" * 50)
    logger.info("HERMES BRIDGE v4.0 (PROTOCOL REVERSE-ENGINEERED)")
    logger.info("Spoofing Key-Value Pair Protocol")
    logger.info("=" * 50)
    async with server: await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())
