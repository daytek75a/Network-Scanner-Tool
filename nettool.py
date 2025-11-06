# Import required Python libraries
import subprocess        # lets us run system commands (like 'ping')
import platform          # used to detect which OS (Windows/Linux/macOS) the code is running on
import socket            # used for networking tasks (like getting local IPs)
import psutil            # system information (CPU, memory, etc.)
import getpass           # used to get the current username
import ipaddress         # used to handle IP addresses
from concurrent.futures import ThreadPoolExecutor, as_completed  # used for running multiple tasks at once (threading)

# A list of common ports that will be scanned by the port scanner
COMMON_PORTS = [
    20, 21, 22, 23, 25, 53, 67, 68, 80, 110, 123, 137, 138, 139, 143,
    161, 389, 443, 445, 465, 514, 587, 631, 993, 995, 1433, 1521,
    3306, 3389, 5900, 6379, 8080
]

# Function to scan a single port on a given host
def scan_port(host: str, port: int, timeout: float = 0.5) -> int | None: #define a function called scan_port that takes variables: host (string), port (integer), and timeout (float) as arguments.
    """Try connecting to a specific port. Returns port if open, otherwise None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # AF_INET tells it to use ipv4 whereas AF_INET6 uses ipv6. SOCK_STREAM uses TCP socket whereas SOCK_DGRAM uses UDP.
    s.settimeout(timeout)                                  # set how long to wait for a response
    try:
        result = s.connect_ex((host, port))  # try to connect; 0 means success (port open)
        if result == 0:
            return port                      # return the port number if it's open
        return None                           # otherwise, return None
    except Exception:
        return None                           # if an error occurs, ignore and return None
    finally:
        s.close()                             # always close the socket to free resources

# Function to scan multiple ports concurrently using threads
def scan_common_ports(host: str, ports: list[int] = COMMON_PORTS, # host calls target = input() which happens under the PORT SCANNER section. ports gets defined as a likst of integers found in COMMON_PORTS.
                      max_workers: int = 50, timeout: float = 0.5) -> list[int]: # thread workers get defined as 50 and timeout as 0.5 seconds. Function returns a list of integers (open ports).
    """Scan a list of common ports on the target host."""
    open_ports = []  # store open ports here
    # ThreadPoolExecutor runs many port scans at once for speed
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # submit all port scan tasks to the executor
        futures = {executor.submit(scan_port, host, p, timeout): p for p in ports}
        # as_completed lets us handle results as they finish
        for fut in as_completed(futures):
            res = fut.result()
            if res:
                open_ports.append(res)  # add open ports to the list
    open_ports.sort()  # sort open ports numerically
    return open_ports

# Function to get the local IP address of the current machine
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # create a UDP socket
    try:
        s.connect(("8.8.8.8", 80))  # connect to a public IP (Google DNS) to find our local IP
        ip = s.getsockname()[0]     # get the local IP used for that connection
        return ip
    except Exception:
        # if something goes wrong, raise an error message
        raise RuntimeError("Could not determine local IP. Check your network connection.")
    finally:
        s.close()  # close the socket no matter what happens

# Function to ping an IP address
def ping(ip):
    param = '-n' if platform.system().lower() == 'windows' else '-c'  # pick correct flag based on OS
    result = subprocess.run(['ping', param, '1', ip], stdout=subprocess.PIPE)  # run the ping command
    if result.returncode == 0:  # returncode 0 means success
        print(f"{ip} is up")    # print IPs that respond

# Function to show detailed system and network info
def show_system_info():
    print("\n--- System Information ---")
    print(f"Operating System: {platform.system()} {platform.release()}")  # OS name and version
    print(f"Username: {getpass.getuser()}")                               # current logged-in user
    print(f"Processor: {platform.processor() or 'Unknown'}")              # CPU name
    print(f"Total RAM: {round(psutil.virtual_memory().total / (1024**3), 2)} GB")  # RAM in GB

    # Try to get GPU info depending on OS
    try:
        if platform.system().lower() == 'windows':
            # On Windows, use the 'wmic' command to list GPU info
            gpu_info = subprocess.check_output("wmic path win32_videocontroller get name", shell=True).decode().strip().split('\n')[1]
            print(f"GPU: {gpu_info}")
        elif platform.system().lower() == 'linux':
            # On Linux, use 'lspci' command and filter for VGA entries
            gpu_info = subprocess.check_output("lspci | grep VGA", shell=True).decode().strip()
            print(f"GPU: {gpu_info}")
        else:
            print("GPU info: Unsupported OS for automatic GPU detection.")
    except Exception:
        print("GPU info: Could not be retrieved.")

    # Get and display local IP address
    try:
        ip = get_local_ip()
        print(f"Local IP Address: {ip}")
    except RuntimeError as e:
        print(e)
    input("\nPress Enter to return to the main menu...")  # wait for user before returning

# Function to show the main menu
def main_menu():
    while True:  # loop keeps the menu running until user chooses to exit
        print("\n=== Network Tool ===")
        print("1. Ping an IP")
        print("2. Scan open ports")
        print("3. Show IP info")
        print("4. Exit")

        choice = input("Enter your choice (1-4): ")

        # ---- PING TOOL ----
        if choice == '1':
            print("\n1. Ping Network")
            print("2. Enter an IP to Ping")
            sub_choice = input("Enter your choice (1-2): ")

            if sub_choice == '1':
                print("Pinging entire local network...")
                try:
                    local_ip = get_local_ip()
                    print(f"Local IP address is: {local_ip}")
                    # Use ipaddress module to generate all IPs in /24 range
                    network = ipaddress.ip_network(local_ip + '/24', strict=False)
                    with ThreadPoolExecutor(max_workers=100) as executor:
                        for ip in network.hosts():  # .hosts() skips network & broadcast addresses
                            executor.submit(ping, str(ip))
                except RuntimeError as e:
                    print(e)
                input("\nPress Enter to return to the main menu...")

            elif sub_choice == '2':
                ip = input("Enter IP address to ping: ")
                print(f"Pinging {ip}...")
                param = '-n' if platform.system().lower() == 'windows' else '-c'
                subprocess.run(['ping', param, '1', ip])
                input("\nPress Enter to return to the main menu...")

        # ---- PORT SCANNER ----
        elif choice == '2':
            target = input("Enter IP address to scan: ")
            print(f"Scanning common ports on {target}...")
            open_ports = scan_common_ports(target, max_workers=50, timeout=0.4)
            if open_ports:
                print(f"Open ports on {target}: {open_ports}")
            else:
                print(f"No common open ports found on {target}.")
            input("\nPress Enter to return to the main menu...")

        # ---- SYSTEM INFO ----
        elif choice == '3':
            show_system_info()

        # ---- EXIT ----
        elif choice == '4':
            print("Exiting Network Tool. Goodbye!")
            break  # stops the main menu loop and ends the program

        else:
            print("Invalid choice. Please enter 1-4.")
            input("Press Enter to try again...")

# Run the program by calling the main menu
if __name__ == "__main__":
    main_menu()
