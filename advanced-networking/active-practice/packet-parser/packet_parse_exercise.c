#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define FRAME_LEN 900U

struct parsed_udp4 {
    uint8_t src[4];
    uint8_t dst[4];
    uint16_t sport;
    uint16_t dport;
    uint16_t ip_total_len;
};

static uint16_t read_be16(const uint8_t *p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | p[1]);
}

static void write_be16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)(value >> 8);
    p[1] = (uint8_t)value;
}

/*
 * Input fixture: 900-byte Ethernet frame.
 * 14-byte Ethernet + 886-byte IPv4 packet.
 * 20-byte IPv4 + 8-byte UDP + 858-byte UDP payload.
 */
static void build_frame(uint8_t frame[FRAME_LEN])
{
    memset(frame, 0xa5, FRAME_LEN);

    memset(frame, 0xff, 6);
    frame[6] = 0x02;
    frame[12] = 0x08;
    frame[13] = 0x00;

    frame[14] = 0x45;
    frame[15] = 0x00;
    write_be16(&frame[16], 886);
    write_be16(&frame[18], 0x1234);
    write_be16(&frame[20], 0x0000);
    frame[22] = 64;
    frame[23] = 17;
    write_be16(&frame[24], 0);
    frame[26] = 192; frame[27] = 0; frame[28] = 2; frame[29] = 10;
    frame[30] = 198; frame[31] = 51; frame[32] = 100; frame[33] = 20;

    write_be16(&frame[34], 53000);
    write_be16(&frame[36], 443);
    write_be16(&frame[38], 866);
    write_be16(&frame[40], 0);
}

/*
 * Fill TODO-01..TODO-08. On failure, leave *out unchanged.
 * Use captured length for every memory bound. Do not write to frame.
 */
static bool parse_udp4(const uint8_t *frame, size_t caplen,
                       struct parsed_udp4 *out)
{
    struct parsed_udp4 parsed = {0};

    /* TODO-01: validate arguments and captured Ethernet header length. */
    /* TODO-02: validate Ethernet type before reading an IPv4 header. */
    /* TODO-03: validate IPv4 version, IHL minimum, and captured IHL bytes. */
    /* TODO-04: validate IPv4 total length against IHL and captured bytes. */
    /* TODO-05: reject MF and non-zero fragment offset. */
    /* TODO-06: require IPv4 Protocol = 17 before reading UDP fields. */
    /* TODO-07: validate UDP length against the IPv4 payload length. */
    /* TODO-08: copy the five output fields, then publish *out once. */

    (void)frame;
    (void)caplen;
    (void)out;
    (void)parsed;
    return false;
}

static unsigned int failures;

static void check(const char *name, bool ok)
{
    printf("%s %s\n", ok ? "PASS" : "FAIL", name);
    if (!ok)
        failures++;
}

int main(void)
{
    uint8_t frame[FRAME_LEN];
    struct parsed_udp4 out = {0};
    bool ok;

    build_frame(frame);
    check("00 big-endian IPv4 length", read_be16(&frame[16]) == 886);
    ok = parse_udp4(frame, sizeof(frame), &out);
    check("01 valid 900-byte IPv4/UDP frame", ok &&
          out.sport == 53000 && out.dport == 443 &&
          out.ip_total_len == 886 &&
          out.src[0] == 192 && out.src[3] == 10 &&
          out.dst[0] == 198 && out.dst[3] == 20);

    check("02 captured Ethernet header too short",
          !parse_udp4(frame, 13, &out));

    build_frame(frame);
    frame[12] = 0x86; frame[13] = 0xdd;
    check("03 wrong EtherType", !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    frame[14] = 0x65;
    check("04 wrong IP version", !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    frame[14] = 0x44;
    check("05 IPv4 IHL below 5", !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    write_be16(&frame[16], 0xffff);
    check("06 IPv4 total length exceeds captured bytes",
          !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    frame[20] = 0x20; frame[21] = 0x00;
    check("07 IPv4 MF fragment", !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    frame[20] = 0x00; frame[21] = 0x01;
    check("08 non-zero IPv4 fragment offset",
          !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    frame[23] = 1;
    check("09 ICMP has no UDP ports",
          !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    write_be16(&frame[38], 7);
    check("10 UDP length below 8",
          !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    write_be16(&frame[38], 867);
    check("11 UDP length exceeds IPv4 payload",
          !parse_udp4(frame, sizeof(frame), &out));

    build_frame(frame);
    check("12 captured frame ends before UDP header",
          !parse_udp4(frame, 41, &out));

    printf("failures=%u\n", failures);
    return failures ? 1 : 0;
}
