from netmiko import ConnectHandler
import yaml

def verify_all_switches(config_file: str):
    """Cek dan tampilkan status VLAN semua switch"""
    config   = yaml.safe_load(open(config_file))
    
    for sw in config['switches']:
        device = {
            'device_type': sw['device_type'],
            'host':        sw['hostname'],
            'username':    sw['username'],
            'password':    sw['password'],
            'secret':      sw['secret'],
        }
        print(f"\n[Switch: {sw['name']}]")
        conn = ConnectHandler(**device)
        conn.enable()
        
        # Cek VLAN
        print(conn.send_command("show vlan brief"))
        
        # Cek interface trunk
        print(conn.send_command("show interfaces trunk"))
        
        conn.disconnect()

if __name__ == "__main__":
    verify_all_switches('vlans.yaml')