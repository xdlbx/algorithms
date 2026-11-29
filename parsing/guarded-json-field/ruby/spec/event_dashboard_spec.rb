# frozen_string_literal: true
require_relative "../guarded_json_field"

RSpec.describe GuardedJSONField do
  let(:rows) do
    [
      '{"id":"01234567890","type":"PullRequestEvent","issue":42}',
      '{"issue":42,"t\u0079pe":"PullRequest\u0045vent"}',
      '{"type":"IssuesEvent","comment":{"type":"PullRequestEvent"}}'
    ].join("\r\n")
  end

  it "counts qualifying events on the same issue separately" do
    expect(described_class.count_type(rows, "PullRequestEvent")).to eq(2)
  end

  it "counts an issue event even when a comment mentions another event type" do
    expect(described_class.count_type(rows, "IssuesEvent")).to eq(1)
  end

  it "allows the final event to omit a newline" do
    expect(described_class.count_type(rows, "IssuesEvent")).to eq(described_class.count_type(rows+"\n", "IssuesEvent"))
  end
end
