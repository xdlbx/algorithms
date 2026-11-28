require_relative '../../../ruby/lib/phase_window_counter'
require_relative '../../../../anchor-mask-counter/ruby/lib/anchor_mask_counter'

STDOUT.binmode
File.open(ARGV.fetch(0), 'rb') do |src|
  total = src.read(4).unpack1('N')
  total.times do
    w, cap, n = src.read(16).unpack('Q>NN')
    keys = src.read(8*n).unpack('Q>*')
    counts = [PhaseWindowCounter.count(keys,w,cap), AnchorMaskCounter.count(keys,w,cap)]
    STDOUT.write(counts.pack('Q>Q>'))
  end
  raise 'extra fixture bytes' unless src.eof?
end
