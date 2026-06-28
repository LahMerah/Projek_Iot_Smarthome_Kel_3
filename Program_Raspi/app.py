import os
from dotenv import load_dotenv
from flask import Flask, request
import paho.mqtt.client as mqtt
from supabase import create_client, Client
import json

basedir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(basedir, "Key.env"))

app = Flask(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASS = os.getenv("MQTT_PASS")
MQTT_TOPIC = os.getenv("MQTT_TOPIC")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(">>> MQTT CONNECTED SUKSES <<<")
    else:
        print(f">>> MQTT GAGAL CONNECT, reason_code: {reason_code} <<<")

def on_publish(client, userdata, mid, reason_code, properties):
    print(f">>> Pesan ter-publish, mid={mid} <<<")

mqtt_client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
mqtt_client.username_pw_set(MQTT_USER, MQTT_PASS)
mqtt_client.on_connect = on_connect
mqtt_client.on_publish = on_publish
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
mqtt_client.loop_start()

def ambil_status_relay():
    """Ambil status relay terkini dari Supabase. Default OFF kalau gagal/error."""
    try:
        result = supabase.table("device_control").select("relay").eq("id", 1).single().execute()
        relay_on = result.data.get("relay", False)
        return "KONTROL_ON" if relay_on else "KONTROL_OFF"
    except Exception as e:
        print(f"Gagal ambil status relay dari Supabase: {e}")
        return "KONTROL_OFF"

@app.route('/api/sensor', methods=['POST'])
def terima_data_sensor():
    data = request.get_json()
    print("Data masuk dari ESP32:", data)

    result = mqtt_client.publish(MQTT_TOPIC, json.dumps(data))
    print(f"Publish result code: {result.rc}")

    status_relay = ambil_status_relay()
    print(f"Status relay dikirim ke ESP32: {status_relay}")
    return status_relay

@app.route('/api/relay/<state>', methods=['GET'])
def set_relay(state):
    """Endpoint manual buat testing langsung dari Raspi (opsional, gak wajib dipakai)."""
    try:
        new_state = state.lower() == "on"
        supabase.table("device_control").update({"relay": new_state}).eq("id", 1).execute()
        return f"Relay diset ke: {'KONTROL_ON' if new_state else 'KONTROL_OFF'}"
    except Exception as e:
        return f"Gagal set relay: {e}", 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)