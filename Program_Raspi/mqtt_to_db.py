import os
from dotenv import load_dotenv
import paho.mqtt.client as mqtt
import json
from supabase import create_client, Client

# Load environment variables dari Key.env
basedir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(basedir, "Key.env"))

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASS = os.getenv("MQTT_PASS")
MQTT_TOPIC = os.getenv("MQTT_TOPIC")

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(">>> MQTT CONNECTED, subscribing ke topic <<<")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f">>> MQTT GAGAL CONNECT, reason_code: {reason_code} <<<")

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        print("Data diterima dari MQTT:", data)

        result = supabase.table("sensor_data").insert({
            "suhu": data.get("suhu"),
            "hum": data.get("hum"),
            "motion": data.get("motion"),
            "gas_raw": data.get("gas_raw")
        }).execute()

        print("Berhasil insert ke Supabase:", result.data)

    except Exception as e:
        print("Error proses data:", e)

client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set(MQTT_USER, MQTT_PASS)
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
client.loop_forever()