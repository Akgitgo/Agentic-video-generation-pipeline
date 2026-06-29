import { useCurrentFrame, interpolate } from 'remotion';

const Scene01: React.FC = () => {
  const frame = useCurrentFrame();

  // Fade out transition
  const fadeOutOpacity = interpolate(frame, [4, 5], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%' }}>
      <img
        src="img_10_candid_laugh.jpg"
        style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: fadeOutOpacity }}
      />
      <div style={{ position: 'absolute', bottom: 80, width: '100%', textAlign: 'center', color: 'white', fontSize: 48 }}>
        Joy shared
      </div>
    </div>
  );
};

export default Scene01;