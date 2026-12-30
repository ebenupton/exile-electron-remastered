// AsyncTaskQueue.hpp (port/web): Clock Signal's task queue for a WebAssembly build without threads.
// build.sh moves the original to AsyncTaskQueue.native.hpp in its CLK copy and puts this in its place.
// Under Emscripten every action runs on the caller's thread: at once when the queue performs automatically,
// otherwise at the next perform() or flush.  Elsewhere the original is used unchanged.
#pragma once
#ifndef __EMSCRIPTEN__
#include "AsyncTaskQueue.native.hpp"
#else
#include <functional>
#include <utility>
#include <vector>
#include "ClockReceiver/TimeTypes.hpp"

namespace Concurrency {

template <typename Performer> struct TaskQueueStorage {
	template <typename... Args> TaskQueueStorage(Args&&... args) :
		performer(std::forward<Args>(args)...), last_fired_(Time::nanos_now()) {}
	Performer performer;
protected:
	void update() { const auto t = Time::nanos_now(); performer.perform(t - last_fired_); last_fired_ = t; }
private:
	Time::Nanos last_fired_;
};
template <> struct TaskQueueStorage<void> {
	TaskQueueStorage() {}
protected:
	void update() {}
};

template <bool perform_automatically, bool start_immediately = true, typename Performer = void>
class AsyncTaskQueue: public TaskQueueStorage<Performer> {
public:
	template <typename... Args> AsyncTaskQueue(Args&&... args) : TaskQueueStorage<Performer>(std::forward<Args>(args)...) {}
	template <typename FuncT> void enqueue(FuncT &&action) {
		actions_.emplace_back(std::forward<FuncT>(action));
		if constexpr (perform_automatically) run();
	}
	size_t size() const { return actions_.size(); }
	void perform() { run(); }
	void stop() { run(); }
	void start() {}
	void lock_flush() { run(); }
	void spin_flush() { run(); }
	~AsyncTaskQueue() { run(); }
private:
	void run() {
		if(running_ || actions_.empty()) return;
		running_ = true;
		while(!actions_.empty()) {
			std::vector<std::function<void(void)>> a; std::swap(a, actions_);
			TaskQueueStorage<Performer>::update();
			for(auto &f : a) f();
		}
		running_ = false;
	}
	std::vector<std::function<void(void)>> actions_;
	bool running_ = false;
};

}
#endif
