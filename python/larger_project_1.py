#!/usr/bin/env python3
import time
import ctypes
from multiprocessing import shared_memory, Process

class Vector3(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("z", ctypes.c_float)
    ]

class SensorData(ctypes.Structure):
    _fields_ = [
        ("sensor_id", ctypes.c_int),
        ("velocity", Vector3),
        ("position", Vector3)
    ]

class BufferState(ctypes.Structure):
    _fields_= [
        ("head_index", ctypes.c_int),
        ("tail_index", ctypes.c_int),
        ("initd", ctypes.c_bool)
    ]

class RingBuffer():
    def __init__(self, shared_memory_name, shared_memory_size_bytes):
        self.shm = shared_memory.SharedMemory(name=shared_memory_name, create=False, size=shared_memory_size_bytes)


        self.buffer_state_size = ctypes.sizeof(BufferState)
        self.buffer_state = BufferState.from_buffer(self.shm.buf[0: self.buffer_state_size])
        
        if (self.buffer_state.initd == False):
            self.buffer_state.head_index = self.buffer_state_size
            self.buffer_state.tail_index = self.buffer_state_size
            self.buffer_state.initd = True
        print(f"Starting value for head and tail {self.buffer_state.head_index}")
        self.element_size = ctypes.sizeof(SensorData) 
        self.buffer_size = shared_memory_size_bytes


    def get_slot(self):
        slot_reference = SensorData.from_buffer(self.shm.buf[self.buffer_state.head_index: self.buffer_state.head_index + self.element_size])
        
        self.buffer_state.head_index = (self.buffer_state.head_index + self.element_size) %  (self.buffer_size - self.buffer_state_size)
        if (self.buffer_state.head_index == 0):
            self.buffer_state.head_index += self.buffer_state_size
        return slot_reference

    def read_element(self):

        if (self.buffer_state.head_index == self.buffer_state.tail_index):
            print("Unable to read, priotizing writing new data")
            return None

        element = SensorData.from_buffer(self.shm.buf[self.buffer_state.tail_index: self.buffer_state.tail_index + self.element_size])
        self.buffer_state.tail_index = (self.buffer_state.tail_index + self.element_size) % (self.buffer_size - self.buffer_state_size)
        if (self.buffer_state.tail_index == 0):
            self.buffer_state.tail_index += self.buffer_state_size
        return element

    def cleanup(self):
        self.shm.close()
        try:
            self.shm.unlink()
        except FileNotFoundError:
            pass

def writer_worker(name, size):
    rb = RingBuffer(name, size)
    counter = 0
    try:
        while True:
            tx_data = rb.get_slot()
            tx_data.sensor_id = counter
            tx_data.velocity.x = float(counter * 1.1)
            counter += 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass

def reader_worker(name, size):
    rb = RingBuffer(name, size)
    try:
        while True:
            rx_data = rb.read_element()
            if(rx_data):
                print(f"Read ID: {rx_data.sensor_id} | Vel_X: {rx_data.velocity.x:.2f}")
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    SHM_NAME = "sensor_stream_01"
    SHM_SIZE = ctypes.sizeof(BufferState) + (ctypes.sizeof(SensorData) * 10)
    shm = shared_memory.SharedMemory(name=SHM_NAME, create=True, size=SHM_SIZE)

    # Spawn processes
    p1 = Process(target=writer_worker, args=(SHM_NAME, SHM_SIZE))
    p2 = Process(target=reader_worker, args=(SHM_NAME, SHM_SIZE))

    p1.start()
    p2.start()

    try:
        p1.join()
        p2.join()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        # Final cleanup from the main process
        temp_shm = shared_memory.SharedMemory(name=SHM_NAME)
        temp_shm.close()
        temp_shm.unlink()