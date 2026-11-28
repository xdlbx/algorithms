require_relative '../../../ruby/lib/anchor_mask_counter'
STDOUT.binmode
File.open(ARGV.fetch(0), 'rb') do |input|
  while (header = input.read(12))
    width, n = header.unpack('Q>N')
    keys = input.read(8*n).unpack('Q>*')
    answer = AnchorMaskCounter.count(keys, width, 1)
    raise 'unexpected result outside anchor' unless answer.between?(0,64)
    STDOUT.write([answer].pack('C'))
  end
end
