import mysql.connector
from pymodbus.client import ModbusTcpClient
import time
from mysql.connector import Error

# --- Configuration ---
DEVICE_IP = '192.168.56.1'
DEVICE_PORT = 502
MODBUS_UNIT_ID = 1
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': 'toor',
    'database': 'test',
    'port': 3306,
}
START_ADDRESS = 0
NUM_REGISTERS = 2
READ_INTERVAL_SECONDS = 5

# SQL query to create the table if it doesn't exist
CREATE_TABLE_QUERY = """
CREATE TABLE IF NOT EXISTS modbus_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    holding_register_1 INT,
    holding_register_2 INT
)
"""

# SQL query to insert data
INSERT_QUERY = """
INSERT INTO modbus_data (holding_register_1, holding_register_2)
VALUES (%s, %s)
"""

def connect_to_modbus():
    """Establishes a connection to the Modbus TCP device."""
    client = ModbusTcpClient(DEVICE_IP, port=DEVICE_PORT)
    if client.connect():
        print(f"Successfully connected to Modbus device at {DEVICE_IP}:{DEVICE_PORT}")
        return client
    else:
        print(f"Failed to connect to Modbus device at {DEVICE_IP}:{DEVICE_PORT}")
        return None

def connect_to_database():
    """Establishes a connection to the MySQL database."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            print(f"Successfully connected to MySQL database: {DB_CONFIG['database']}")
            return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None
    return None

def main():
    """Main function to run the data acquisition loop."""
    modbus_client = connect_to_modbus()
    db_connection = connect_to_database()

    if not modbus_client or not db_connection:
        print("Initialization failed. Exiting.")
        return

    cursor = db_connection.cursor()
    
    try:
        # Ensure the table exists
        cursor.execute(CREATE_TABLE_QUERY)
        db_connection.commit()
        print("Database table ready.")

        while True:
            # Read holding registers
            response = modbus_client.read_holding_registers(START_ADDRESS, count=NUM_REGISTERS)

            # Check if the request was successful
            if response.isError():
                print(f"Modbus Error: {response}")
            else:
                data = response.registers
                print(f"Read data: {data}")

                # Insert the data into the MySQL database
                try:
                    cursor.execute(INSERT_QUERY, (data[0], data[1]))
                    db_connection.commit()
                    print("Data inserted into DB successfully.")
                except Error as db_err:
                    print(f"Database insertion error: {db_err}")
                    # Rollback in case of error
                    db_connection.rollback()

            # Wait before the next read
            time.sleep(READ_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("Script terminated by user (Ctrl+C).")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        # Close connections
        if cursor:
            cursor.close()
        if modbus_client:
            modbus_client.close()
            print("Modbus connection closed.")
        if db_connection and db_connection.is_connected():
            db_connection.close()
            print("MySQL connection closed.")

if __name__ == "__main__":
    main()