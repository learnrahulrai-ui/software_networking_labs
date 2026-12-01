#include <algorithm>
#include <cstddef>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
#include <utility>

// Offline results: 4096, 2048, -11, 10240; request = 16384 bytes.
// Expected accepted positions: 4096, 6144, 6144, 16384.
// -11 models EAGAIN; this fixture does not invoke a real socket.
enum class State { pending, blocked, complete, failed };
struct Transfer {
    std::string payload;
    std::size_t accepted = 0;
};

void check(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

// Test oracle: request -> scripted return -> recorded accepted prefix.
// No live network or kernel changes. The oracle checks the caller's arguments.
class ScriptedWriter {
    const std::string original_;
    const std::vector<int> results_;
    std::size_t call_ = 0;
    std::string wire_;
public:
    ScriptedWriter(std::string original, std::vector<int> results)
        : original_(std::move(original)), results_(std::move(results)) {}
    int send(std::string_view requested) {
        check(call_ < results_.size(), "unexpected send call");
        check(requested == std::string_view(original_).substr(wire_.size()),
              "wrong suffix: skipped, repeated or altered data");
        const int result = results_.at(call_++);
        if (result > 0) {
            const auto n = static_cast<std::size_t>(result);
            check(n <= requested.size(), "invalid scripted result");
            wire_.append(requested.substr(0, n));
        }
        return result;
    }
    const std::string& wire() const { return wire_; }
    std::size_t calls() const { return call_; }
};

// TODO: perform at most one send attempt; determine state and update progress.
// TODO: handle empty input, completion, would-block, fatal error and zero return.
// Rare trap: signed error converted to size_t becomes a huge positive value.
State advance(Transfer& transfer, ScriptedWriter& writer) {
    (void)transfer;
    (void)writer;
    throw std::logic_error("TODO: advance");
}

// Generate distinct consecutive segments: repeated identical bytes conceal offset bugs.
std::string sample(std::size_t n) {
    std::string s;
    for (std::size_t i = 0; i < n; ++i) {
        s.push_back(static_cast<char>((i ^ (i >> 8)) % 251));
    }
    return s;
}

void test_partial() {
    Transfer t{sample(16384)};
    ScriptedWriter w(t.payload, {4096, 2048, -11, 10240});
    const std::vector<std::size_t> expected{4096, 6144, 6144, 16384};
    const std::vector<State> states{State::pending, State::pending,
                                    State::blocked, State::complete};
    for (std::size_t i = 0; i < expected.size(); ++i) {
        check(advance(t, w) == states.at(i), "wrong state");
        check(t.accepted == expected.at(i), "wrong accepted count");
    }
    check(w.wire() == t.payload, "stream mismatch");
    check(w.calls() == 4, "wrong send count");
}

void test_edges() {
    Transfer empty{std::string{}};
    ScriptedWriter none(empty.payload, {});
    check(advance(empty, none) == State::complete && none.calls() == 0,
          "empty transfer should not send");
    Transfer fatal{sample(13)};
    ScriptedWriter fail(fatal.payload, {-32});
    check(advance(fatal, fail) == State::failed && fatal.accepted == 0,
          "fatal error changed progress");
    Transfer zero{sample(13)};
    ScriptedWriter stall(zero.payload, {0});
    check(advance(zero, stall) == State::blocked && zero.accepted == 0,
          "zero-progress fixture policy violated");
}

int main() {
    try { test_partial(); test_edges(); }
    catch (const std::logic_error& e) { std::cerr << e.what() << '\n'; return 2; }
    catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
    std::cout << "PASS\n";
}
