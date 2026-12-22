function m = fm_discriminator_blk(i_in, q_in)
%FM_DISCRIMINATOR_BLK  Quadrature FM discriminator, one sample per call.
%  i_in, q_in  received I and Q at 456 kHz
%  m           recovered MPX (1.0 = 75 kHz deviation)
persistent prev
if isempty(prev)
    prev = complex(1, 0);
end
x = complex(i_in, q_in);
m = angle(x * conj(prev)) * 456000 / (2*pi*75000);
prev = x;
end
