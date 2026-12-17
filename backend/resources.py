"""Resource types and their starting quantities."""
from enum import IntEnum


class ResourceType(IntEnum):
    """The number of each resource is its place in the fixed acquisition order.

    Every class takes resources from the lowest number to the highest. In
    Phase 3 this rule is what prevents circular wait.
    """
    CLASSROOM = 1
    PROJECTOR = 2
    MICROPHONE = 3
    ATTENDANCE_DEVICE = 4

    @property
    def label(self):
        return self.name.replace("_", " ").title()


INITIAL_CAPACITY = {
    ResourceType.CLASSROOM: 2,
    ResourceType.PROJECTOR: 1,
    ResourceType.MICROPHONE: 1,
    ResourceType.ATTENDANCE_DEVICE: 2,
}
