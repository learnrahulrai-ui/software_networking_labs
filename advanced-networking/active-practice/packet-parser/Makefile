CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror

.PHONY: all test clean
all: packet_parse_exercise

packet_parse_exercise: packet_parse_exercise.c
	$(CC) $(CFLAGS) -o $@ $<

test: packet_parse_exercise
	./packet_parse_exercise

clean:
	$(RM) packet_parse_exercise
