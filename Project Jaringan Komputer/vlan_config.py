#!/usr/bin/env python3
"""
Otomatisasi Konfigurasi VLAN - Cisco Switch
Menggunakan Netmiko untuk koneksi SSH
"""

import yaml
import json
import logging
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, AuthenticationException
from datetime import datetime

# Setup logging
logging.basicConfig(
    filename='vlan_config.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_config(config_file: str) -> dict:
    """Load konfigurasi dari file YAML"""
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)

def connect_to_switch(switch_info: dict):
    """Buat koneksi SSH ke switch"""
    device = {
        'device_type': switch_info['device_type'],
        'host':        switch_info['hostname'],
        'username':    switch_info['username'],
        'password':    switch_info['password'],
        'secret':      switch_info['secret'],
        'timeout':     20,
    }
    print(f"[+] Menghubungkan ke {switch_info['name']} ({switch_info['hostname']})...")
    connection = ConnectHandler(**device)
    connection.enable()  # Masuk ke privileged mode
    return connection

def create_vlan(connection, vlan_id: int, vlan_name: str) -> bool:
    """Buat VLAN di switch"""
    commands = [
        f"vlan {vlan_id}",
        f"name {vlan_name}",
        "exit"
    ]
    try:
        output = connection.send_config_set(commands)
        print(f"  [✓] VLAN {vlan_id} ({vlan_name}) berhasil dibuat")
        logging.info(f"VLAN {vlan_id} {vlan_name} created: {output}")
        return True
    except Exception as e:
        print(f"  [✗] Gagal membuat VLAN {vlan_id}: {e}")
        logging.error(f"Failed VLAN {vlan_id}: {e}")
        return False

def assign_access_port(connection, port: str, vlan_id: int) -> bool:
    """Set port sebagai access port dan assign ke VLAN"""
    commands = [
        f"interface {port}",
        "switchport mode access",
        f"switchport access vlan {vlan_id}",
        "no shutdown",
        "exit"
    ]
    try:
        output = connection.send_config_set(commands)
        print(f"  [✓] Port {port} → VLAN {vlan_id} (access mode)")
        logging.info(f"Port {port} assigned to VLAN {vlan_id}")
        return True
    except Exception as e:
        print(f"  [✗] Gagal assign port {port}: {e}")
        return False

def assign_trunk_port(connection, port: str, vlans: list) -> bool:
    """Set port sebagai trunk port"""
    vlan_list = ",".join(str(v['id']) for v in vlans)
    commands = [
        f"interface {port}",
        "switchport mode trunk",
        f"switchport trunk allowed vlan {vlan_list}",
        "no shutdown",
        "exit"
    ]
    try:
        output = connection.send_config_set(commands)
        print(f"  [✓] Port {port} → Trunk (VLANs: {vlan_list})")
        return True
    except Exception as e:
        print(f"  [✗] Gagal set trunk port {port}: {e}")
        return False

def verify_vlan(connection) -> str:
    """Verifikasi VLAN yang sudah dikonfigurasi"""
    output = connection.send_command("show vlan brief")
    return output

def save_config(connection) -> bool:
    """Simpan konfigurasi ke NVRAM"""
    output = connection.send_command("write memory")
    if "OK" in output or "Building configuration" in output:
        print("  [✓] Konfigurasi disimpan ke NVRAM")
        return True
    return False

def configure_switch(switch_info: dict, vlans: list):
    """Fungsi utama: konfigurasi lengkap satu switch"""
    print(f"\n{'='*50}")
    print(f"Konfigurasi Switch: {switch_info['name']}")
    print(f"{'='*50}")

    try:
        # 1. Koneksi SSH
        conn = connect_to_switch(switch_info)

        # 2. Buat semua VLAN
        print("\n[*] Membuat VLAN...")
        for vlan in vlans:
            create_vlan(conn, vlan['id'], vlan['name'])

        # 3. Assign Access Ports
        print("\n[*] Mengkonfigurasi Access Ports...")
        for vlan in vlans:
            if 'ports_access' in vlan:
                for port in vlan['ports_access']:
                    assign_access_port(conn, port, vlan['id'])

        # 4. Assign Trunk Ports
        print("\n[*] Mengkonfigurasi Trunk Ports...")
        for vlan in vlans:
            if 'ports_trunk' in vlan:
                for port in vlan['ports_trunk']:
                    assign_trunk_port(conn, port, vlans)

        # 5. Verifikasi
        print("\n[*] Verifikasi Konfigurasi VLAN:")
        vlan_output = verify_vlan(conn)
        print(vlan_output)

        # 6. Simpan konfigurasi
        save_config(conn)

        # 7. Tutup koneksi
        conn.disconnect()
        print(f"\n[✓] Selesai konfigurasi {switch_info['name']}")

    except NetmikoTimeoutException:
        print(f"[✗] Timeout! Tidak bisa terhubung ke {switch_info['hostname']}")
        logging.error(f"Timeout connecting to {switch_info['hostname']}")
    except AuthenticationException:
        print(f"[✗] Autentikasi gagal untuk {switch_info['hostname']}")
        logging.error(f"Auth failed for {switch_info['hostname']}")
    except Exception as e:
        print(f"[✗] Error: {e}")
        logging.error(f"Unexpected error: {e}")

def main():
    print("=" * 60)
    print("  OTOMATISASI KONFIGURASI VLAN - CISCO SWITCH")
    print(f"  Waktu: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Load config
    config = load_config('vlans.yaml')
    vlans  = config['vlans']

    # Konfigurasi tiap switch
    for switch in config['switches']:
        configure_switch(switch, vlans)

    print("\n[✓] Semua switch selesai dikonfigurasi!")

if __name__ == "__main__":
    main()