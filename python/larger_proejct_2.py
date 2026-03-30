from multiprocessing import shared_memory, Process, Value
import struct
import time

TYPE_MAP = {
    'uint64': ('Q', 8),
    'float32': ('f', 4)
}

class SharedMemoryDescriptor:
    """A descriptor that reads/writes directly to a specific offset in a buffer."""
    def __init__(self, offset, fmt):
        self.offset = offset
        self.fmt = fmt

    def __get__(self, instance, owner):
        if instance is None: return self
        # [0] is needed because unpack_from returns a tuple
        return struct.unpack_from(self.fmt, instance._shared_memory.buf, instance.offset + self.offset)[0]
    
    def __set__(self, instance, value):
        struct.pack_into(self.fmt, instance._shared_memory.buf, instance.offset + self.offset, value)
        

class SharedMessage(type):
    
    _shared_memory = shared_memory.SharedMemory(name="shared_buffer2", create=True, size=1024)
    struct.pack_into("i",_shared_memory.buf,0, struct.calcsize("i")) # Save space for index


    def __new__(cls, name, bases, dct, **kwargs):
        annotations = dct.get('__annotations__', {})

        relative_offset = 0

        def __init__(self):
            # 1. Read current global offset head
            current_head = struct.unpack_from("i", self._shared_memory.buf, 0)[0]
            
            # 2. Claim this memory for the instance
            self.offset = current_head
            print(f"Instance created: {name} base offset allocated at {self.offset}")
            
            # 3. Advance the global offset head for the next object
            new_head = current_head + self._struct_size
            struct.pack_into("i", self._shared_memory.buf, 0, new_head)
        
        for field_name, field_type in annotations.items():
            fmt, size = TYPE_MAP[field_type]
            dct[field_name] = SharedMemoryDescriptor(relative_offset, fmt)
            relative_offset += size
        
        dct["_shared_memory"] = cls._shared_memory
        dct["_struct_size"] = relative_offset

        dct["__init__"] = __init__
        
        return super().__new__(cls, name, bases, dct, **kwargs)
    
    def __del__(self):
        self._shared_memory.close
        self._shared_memory.unlink


class IMUData(metaclass=SharedMessage):
    timestamp: 'uint64'
    accel_x: 'float32'
    accel_y: 'float32'
    accel_z: 'float32'

class RobotPose(metaclass=SharedMessage):
    x: 'float32'
    y: 'float32'
    z: 'float32'
    roll: 'float32'
    pitch: 'float32'
    yaw: 'float32'
    data: 'float32'
    data2: 'float32'
    data3: 'float32'    
    data4: 'float32'
    data5: 'float32'
    data6: 'float32'

class IPC():

   def __init__(self):
        self._shared_memory = shared_memory.SharedMemory(name="shared_buffer1", create=True, size=1024)

        self.head_index = 0
        self.tail_index = 0

def writer_worker():

    imu_data = IMUData()
    imu_data2 = IMUData()
    robot_data = RobotPose()

    print(imu_data.offset)
    print(imu_data2.offset)
    print(robot_data.offset)
    while True:
        print("sleeping")
        time.sleep(1)


def reader_worker():
    pass




# --- EXECUTION AND TESTING BLOCK ---
if __name__ == "__main__":
  # Spawn processes

    writer_worker()

    
