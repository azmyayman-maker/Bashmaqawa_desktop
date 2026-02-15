class Container:
    """
    Simple Dependency Injection Container.
    Holds singletons for Services, Repositories, and Configuration.
    """
    _instances = {}

    @classmethod
    def register(cls, interface, instance):
        cls._instances[interface] = instance

    @classmethod
    def resolve(cls, interface):
        if interface not in cls._instances:
            raise Exception(f"Service {interface} not registered.")
        return cls._instances[interface]

    @classmethod
    def clear(cls):
        cls._instances.clear()

# Global accessor
container = Container()
