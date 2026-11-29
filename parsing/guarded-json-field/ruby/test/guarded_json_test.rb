# frozen_string_literal: true
require "minitest/autorun"
require_relative "../guarded_json_field"

class GuardedJSONTest < Minitest::Test
  TARGET = "PullRequestEvent"
  PREFIX = '{"id":"01234567890",'
  def check(lines, value, expected)
    data = lines.is_a?(Array) ? lines.join("\n") : lines
    api = if ENV["GUARDED_DUAL_LIBRARY"]
      require_relative "../benchmarks/dual_width_api"
      DualWidthAPI
    elsif ENV["GUARDED_NOSJ_LIBRARY"]
      require_relative "../benchmarks/replication_api"
      ReplicationAPI
    elsif ENV["GUARDED_REFINEMENT_LIBRARY"]
      require_relative "../refined_json_field"
      RefinedJSONField
    else
      GuardedJSONField
    end
    api::METHODS.each do |method|
      assert_equal expected, api.count_type(data, value, method: method), method.to_s
    end
  end

  def test_escapes_nested_reordered_and_nonstrings
    cases = [
      [PREFIX + '"type":"PullRequestEvent","payload":{"type":0}}', 1],
      [PREFIX + '"type":"PullRequestEven\u0074"}', 1],
      ['{"t\u0079pe":"PullRequestEvent"}', 1],
      ['{"payload":[{"type":"PullRequestEvent"}],"type":"PushEvent"}', 0],
      [' { "payload": { "text": "\"type\":\"PullRequestEvent\"" }, "type" : "PullRequestEvent" } ', 1],
      ['{"type":{"type":"PullRequestEvent"}}', 0],
      ['{"id":"0123456789:","type":"PullRequestEvent"}', 1],
      ['{"type":"PullRequestEventx"}', 0],
      ['{}', 0], ['{"type":null}', 0], ['{"type":true}', 0],
      ['{"type":123.45e-6}', 0], ['{"type":[]}', 0],
      ['{"type":"not this one","nested":["PullRequestEvent"]}', 0],
      ['{"prior":1e1000000,"type":"PullRequestEvent"}', 1]
    ]
    cases.each { |s,n| check(s, TARGET, n) }
    text = cases.map(&:first).join("\r\n")
    check(text, TARGET, cases.sum(&:last))
    check(text + "\r\n", TARGET, cases.sum(&:last))
    check("", TARGET, 0)
  end

  def test_scalar_boundaries_and_long_values
    ["", "🚀", "é", "e\u0301", "\0", "\b\n", '/', '"', '\\', "x"*64, "x"*65, "x"*2000].each do |value|
      check([PREFIX + '"type":' + JSON.generate(value) + "}", '{"type":false}'], value, 1)
    end
    check('{"\u0074ype":"\uD83D\uDE80"}', "🚀", 1)
    check('{"type":"e\u0301"}', "é", 0)
    check('{"prior":' + "["*1500 + "0" + "]"*1500 + ',"type":"🚀"}', "🚀", 1)
    check('{"ignored":"' + "x"*1_100_000 + '","type":"🚀"}', "🚀", 1)
  end

  def test_counterexamples_across_a_mixed_batch
    rng = Random.new(573)
    strings = [TARGET, "Nested", "not found", "", "😀", "é", "\\", "\n", "e\u0301"]
    values = strings + [nil, 123, true, [TARGET], {"type"=>TARGET}]
    counts = Hash.new(0)
    rows = Array.new(4_097) do |i|
      value = values.sample(random: rng)
      fields = {"id"=>format("%011d", i), "type"=>value, "p"=>[{"type"=>TARGET}, "\"\\"]}
      fields.delete("type") if i % 17 == 0
      counts[fields["type"]] += 1 if fields["type"].is_a?(String)
      fields = fields.to_a.shuffle(random: rng).to_h if i.odd?
      text = i % 3 == 0 ? JSON.generate(fields, ascii_only: true) : JSON.generate(fields)
      text = text.sub('"type":', '"t\u0079pe":') if i % 11 == 0
      text
    end
    strings.each { |query| check(rows, query, counts[query]) }
  end

  def test_framing_at_every_neon_lane
    first = '{"type":"PullRequestEvent"}'
    tail = first
    64.times do |lane|
      # LF at 64 + lane, then another LF in or directly after the same block.
      data = first.ljust(64 + lane) + "\n{}\n" + tail
      check(data, TARGET, 2)
      check(data + "\r\n", TARGET, 2)
    end
  end

  def test_id_widths_and_escape_boundaries
    (0..13).each do |width|
      id = "3" * width
      [63, 64, 65].each do |length|
        value = "q" * length
        check(%({"id":"#{id}","type":"#{value}"}), value, 1)
      end
      check(%({"id":"#{id}","type":"PullRequestEven\\u0074"}), TARGET, 1)
      check(%({"id":"#{id}","payload":{"type":"PullRequestEvent"},"type":false}), TARGET, 0)
    end
  end

  def test_digit_guard_and_false_positive_raw_hits
    (0...11).each do |pos|
      ['/', ':', 'A', 'é', '\\u0030'].each do |character|
        id = "01234567890".dup
        id[pos] = character
        check('{"id":"' + id + '","type":"Other","payload":"PullRequestEvent"}', TARGET, 0)
      end
    end
  end
end
