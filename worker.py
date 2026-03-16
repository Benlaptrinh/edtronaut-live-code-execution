from rq import Connection, Worker

from app.core.database import Base, engine
from app.services.queue import get_queue, get_redis_connection

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)

    queue = get_queue()
    redis_conn = get_redis_connection()

    with Connection(redis_conn):
        worker = Worker([queue.name])
        worker.work(with_scheduler=True)
