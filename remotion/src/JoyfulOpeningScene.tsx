import {useCurrentFrame, interpolate} from 'remotion';
import {Sequence} from 'remotion';

const Scene01: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Fade in transition for first 30 frames (1 second)
  const fadeIn = interpolate(frame, [0, 30], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp'
  });
  
  // Fade out transition for last 30 frames (1 second)
  const fadeOut = interpolate(frame, [120, 150], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp'
  });
  
  // Combined opacity for the scene
  const opacity = fadeIn * fadeOut;
  
  return (
    <Sequence from={0} durationInFrames={150}>
      <div style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        opacity: opacity
      }}>
        <img 
          src="img_10_candid_laugh" 
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover'
          }} 
        />
        <div style={{
          position: 'absolute',
          bottom: 80, 
          width: '100%', 
          textAlign: 'center', 
          color: 'white', 
          fontSize: 48,
          opacity: opacity
        }}>
          Joy unfolding
        </div>
      </div>
    </Sequence>
  );
};

export const JoyfulOpeningComposition: React.FC = () => {
  return (
    <Scene01 />
  );
};