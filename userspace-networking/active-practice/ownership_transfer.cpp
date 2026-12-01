#include <cstdint>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <utility>

// Initial rooms: [spring, feathers] and [mouse].
// Contract: transfer first object, preserve its identity; no destruction until owner teardown.
// Additional policies: empty source or source == destination returns false, unchanged.
struct Toy {
    inline static int live = 0;
    inline static int destroyed = 0;
    std::string name;
    explicit Toy(std::string s) : name(std::move(s)) { ++live; }
    ~Toy() { --live; ++destroyed; }
    Toy(const Toy&) = delete;
    Toy& operator=(const Toy&) = delete;
};
struct Room {
    std::string name;
    std::vector<std::unique_ptr<Toy>> toys;
};
void check(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

// TODO: validate inputs and transfer the object with correct ownership.
// TODO: account for iterator invalidation and exceptions; no raw unowned interval.
// Rare trap: source and destination can alias the same Room.
bool transfer_first(Room& from, Room& to) {
    (void)from;
    (void)to;
    throw std::logic_error("TODO: transfer_first");
}

// Fixture construction -> transfer -> identity and lifetime checks -> scope teardown.
void test_transfer() {
    const int before = Toy::destroyed;
    {
        Room from{"Living", {}}, to{"Bedroom", {}};
        from.toys.push_back(std::make_unique<Toy>("spring"));
        from.toys.push_back(std::make_unique<Toy>("feathers"));
        to.toys.push_back(std::make_unique<Toy>("mouse"));
        // Capture actual address while object is alive; integer comparison is not a dereference.
        const auto identity = reinterpret_cast<std::uintptr_t>(from.toys.at(0).get());
        check(Toy::live == 3, "fixture live count");
        check(transfer_first(from, to), "transfer rejected");
        check(from.toys.size() == 1 && to.toys.size() == 2, "wrong sizes");
        check(Toy::destroyed == before && Toy::live == 3, "lifetime changed");
        check(from.toys.at(0) && to.toys.at(0) && to.toys.at(1), "null owner");
        check(reinterpret_cast<std::uintptr_t>(to.toys.at(1).get()) == identity,
              "object identity changed");
        check(from.toys.at(0)->name == "feathers", "source order wrong");
        check(to.toys.at(0)->name == "mouse" && to.toys.at(1)->name == "spring",
              "destination order wrong");
    }
    check(Toy::live == 0 && Toy::destroyed - before == 3, "teardown mismatch");
}
void test_edges() {
    Room empty{"Empty", {}}, dest{"Dest", {}};
    check(!transfer_first(empty, dest), "empty source policy");
    dest.toys.push_back(std::make_unique<Toy>("only"));
    check(!transfer_first(dest, dest), "alias policy");
    check(dest.toys.size() == 1 && dest.toys.at(0) &&
          dest.toys.at(0)->name == "only", "alias altered room");
}
int main() {
    try { test_transfer(); test_edges(); }
    catch (const std::logic_error& e) { std::cerr << e.what() << '\n'; return 2; }
    catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
    std::cout << "PASS\n";
}
